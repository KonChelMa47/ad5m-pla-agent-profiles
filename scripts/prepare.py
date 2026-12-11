"""Build an Orca project from STL files and installed vendor presets. Never prints."""
from pathlib import Path
import argparse, hashlib, json, math, zipfile
import xml.etree.ElementTree as E
import numpy as np
import trimesh
from profiles import presets, SPECS

NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PNS='http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
E.register_namespace('',NS);E.register_namespace('p',PNS)
q=lambda name:'{'+NS+'}'+name
META={'name','type','inherits','from','instantiation','version','setting_id','compatible_printers','compatible_printers_condition'}

def settings(resources, nozzle):
    lookup={}
    for folder in [resources/'Flashforge',resources]:
        for path in sorted(folder.rglob('*.json')):lookup.setdefault(path.stem,path)
    def resolve(name, seen=()):
        if name in seen:raise ValueError('Cyclic preset inheritance')
        if name not in lookup:raise ValueError(f'Missing vendor preset: {name}; install Flashforge AD5M profiles')
        d=json.loads(lookup[name].read_text(encoding='utf-8-sig'))
        base=resolve(d['inherits'],(*seen,name)) if d.get('inherits') else {}
        base.update({k:v for k,v in d.items() if k not in META});return base
    out={};ps=presets(nozzle)
    for kind in ['process','filament','machine']:
        d=ps[kind];out.update(resolve(d['inherits']));out.update({k:v for k,v in d.items() if k not in META})
    out.update(curr_bed_type='Textured PEI Plate',print_settings_id=ps['process']['name'],
               printer_settings_id=ps['machine']['name'],filament_settings_id=[ps['filament']['name']],
               different_settings_to_system=[';'.join(k for k in ps[t] if k not in META) for t in ['process','filament','machine']])
    return out

def build(resources,nozzle,models,output):
    config=settings(resources,nozzle)
    model=E.Element(q('model'),unit='millimeter',attrib={'requiredextensions':'p','{http://www.w3.org/XML/1998/namespace}lang':'en-US'})
    E.SubElement(model,q('metadata'),name='Application').text='Orca-Flashforge-2.2.0.0'
    E.SubElement(model,q('metadata'),name='BambuStudio:3mfVersion').text='1'
    res=E.SubElement(model,q('resources'));build_el=E.SubElement(model,q('build'))
    cfg=E.Element('config');rels=E.Element('Relationships',xmlns=REL);files={};report=[];boxes=[]
    for i,item in enumerate(models,1):
        path=Path(item['file']);mesh=trimesh.load_mesh(path,force='mesh')
        if not mesh.is_watertight or mesh.volume<=0:raise ValueError(f'{path.name}: not a closed positive-volume mesh')
        rotation=item.get('rotate',[0,0,0])
        if len(rotation)!=3:raise ValueError('rotate must be X,Y,Z degrees')
        mesh.apply_transform(trimesh.transformations.euler_matrix(*map(math.radians,rotation),axes='sxyz'))
        size=mesh.extents.copy();mesh.vertices-=mesh.bounds.mean(0)
        x,y=map(float,item.get('xy',[0,0]));box=[x-size[0]/2,y-size[1]/2,x+size[0]/2,y+size[1]/2]
        if min(box[:2]) < -100 or max(box[2:]) >100 or size[2]>220:raise ValueError('Model outside reserved +/-100 mm area or Z220')
        for b in boxes:
            if not (box[2]+5<=b[0] or b[2]+5<=box[0] or box[3]+5<=b[1] or b[3]+5<=box[1]):raise ValueError('Models need 5 mm bounding-box separation')
        boxes.append(box);oid=2*i;partid=oid-1;filename=f'3D/Objects/object_{i}.model'
        obj=E.SubElement(res,q('object'),id=str(oid),type='model')
        components=E.SubElement(obj,q('components'))
        E.SubElement(components,q('component'),objectid=str(partid),attrib={'{'+PNS+'}path':'/'+filename})
        rt=E.Element(q('model'),unit='millimeter');rr=E.SubElement(rt,q('resources'));ob=E.SubElement(rr,q('object'),id=str(partid),type='model')
        me=E.SubElement(ob,q('mesh'));vs=E.SubElement(me,q('vertices'));ts=E.SubElement(me,q('triangles'))
        for v in mesh.vertices:E.SubElement(vs,q('vertex'),**dict(zip(['x','y','z'],map(str,v))))
        for f in mesh.faces:E.SubElement(ts,q('triangle'),**dict(zip(['v1','v2','v3'],map(str,f))))
        files[filename]=E.tostring(rt,encoding='utf-8',xml_declaration=True)
        E.SubElement(rels,'Relationship',Id=f'rel{i}',Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel',Target='/'+filename)
        E.SubElement(build_el,q('item'),objectid=str(oid),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} {size[2]/2}',printable='1')
        co=E.SubElement(cfg,'object',id=str(oid))
        E.SubElement(co,'metadata',key='name',value=path.stem)
        part=E.SubElement(co,'part',id=str(partid),subtype='normal_part')
        E.SubElement(part,'metadata',key='name',value=path.stem)
        # The only allowed object overrides are intentional strength choices.
        for k,v in item.get('strength',{}).items():
            if k not in ['wall_loops','sparse_infill_density']:raise ValueError(f'Unsupported strength key: {k}')
            if k=='wall_loops' and not 3<=int(v)<=12:raise ValueError('wall_loops must be 3..12')
            if k=='sparse_infill_density' and not 30<=float(str(v).rstrip('%'))<=100:raise ValueError('infill must be 30..100%')
            E.SubElement(co,'metadata',key=k,value=str(v))
        base=(np.abs(mesh.triangles[:,:,2]+size[2]/2)<1e-5).all(1)
        down=(mesh.face_normals[:,2]<-.708)&(mesh.triangles_center[:,2]>-size[2]/2+.05)
        report.append(dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),size_mm=size.tolist(),
                           bed_contact_mm2=float(mesh.area_faces[base].sum()),steep_downface_mm2=float(mesh.area_faces[down].sum())))
    plate=E.SubElement(cfg,'plate')
    for k,v in [('plater_id','1'),('plater_name','AD5M Agent PLA '+nozzle),('locked','false')]:E.SubElement(plate,'metadata',key=k,value=v)
    for i in range(1,len(models)+1):
        mi=E.SubElement(plate,'model_instance')
        for k,v in [('object_id',str(2*i)),('instance_id','0'),('identify_id',str(200+i))]:E.SubElement(mi,'metadata',key=k,value=v)
    files.update({'3D/3dmodel.model':E.tostring(model,encoding='utf-8',xml_declaration=True),
                  '3D/_rels/3dmodel.model.rels':E.tostring(rels,encoding='utf-8',xml_declaration=True),
                  'Metadata/model_settings.config':E.tostring(cfg,encoding='utf-8',xml_declaration=True),
                  'Metadata/project_settings.config':json.dumps(config).encode(),
                  '[Content_Types].xml':b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
                  '_rels/.rels':b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model"/></Relationships>'})
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        for name,value in files.items():z.writestr(name,value)
    output.with_suffix('.report.json').write_text(json.dumps({'nozzle':nozzle,'models':report,'note':'Geometry warnings need human/agent preview; no support-free guarantee.'},indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--resources',type=Path,required=True,help='Installed Orca resources/profiles directory')
    p.add_argument('--nozzle',choices=SPECS,required=True);p.add_argument('--layout',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();layout=json.loads(a.layout.read_text(encoding='utf-8-sig'))
    if not isinstance(layout,list) or not layout:raise ValueError('Layout must be a nonempty array')
    for item in layout:item['file']=str((a.layout.parent/item['file']).resolve())
    print(json.dumps(build(a.resources,a.nozzle,layout,a.out),indent=2))
