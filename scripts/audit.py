"""Fail-closed checks for this repository's exported Orca G-code; optional verified copy."""
from pathlib import Path
import argparse, hashlib, json, re, shutil
from profiles import SPECS

def audit(path,nozzle):
    path=Path(path);raw=path.read_bytes();s=raw.decode('utf-8-sig').replace('\r\n','\n');spec=SPECS[nozzle]
    def require(ok,msg):
        if not ok:raise ValueError(msg)
    def config(key,value):
        match=re.search(r'^; '+re.escape(key)+r' = (.+)$',s,re.M)
        require(match is not None and match[1].strip()==value,f'Expected {key}={value}')
    config('nozzle_diameter',nozzle);config('filament_type','PLA');config('brim_type','no_brim')
    config('layer_height',str(spec['layer']));config('initial_layer_print_height',str(spec['first']))
    require('; EXECUTABLE_BLOCK_END' in s[-1500:],'Incomplete export')
    require(';TYPE:Support' not in s and ';TYPE:Brim' not in s,'Unexpected support/brim')
    require('M104 S0' in s[-1500:],'No final nozzle shutdown')
    begin=s.index('; EXECUTABLE_BLOCK_START');end=s.index(';LAYER_CHANGE',begin)
    start=s[begin:end];require(f'AD5M_AGENT_HIGH_PARK_V1 nozzle={nozzle}' in start,'Wrong startup revision')
    xyz=[None,None,None];waits=[];positive=[];retracted=0.;absolute=False;relative_e=False
    for line in start.splitlines():
        line=line.split(';')[0].strip()
        if line=='G90':absolute=True
        if line=='M83':relative_e=True
        if line.startswith('M109'):
            require(xyz[2]==10,'Heating wait is not at Z10');waits.append(line)
        if line.startswith(('G0 ','G1 ')):
            require(absolute and relative_e,'Unknown position/extrusion modes')
            d={k:float(v) for k,v in re.findall(r'([XYZEF])([-0-9.]+)',line)}
            new=[d.get(k,xyz[i]) for i,k in enumerate('XYZ')]
            if d.get('E',0)>0:
                require(new[:2]!=xyz[:2],'Stationary positive startup extrusion')
                require(abs(new[2]-spec['purge_z'])<1e-6,'Unexpected purge height')
                positive.append(d['E'])
            if d.get('E',0)<0:
                require(waits==['M109 S180'],'Retraction before warm-up or wrong order');retracted+=d['E']
            xyz=new
            for v in xyz[:2]:require(v is None or -110<=v<=110,'Startup outside bed')
    require(waits==['M109 S180','M109 S225'],'Unexpected temperature waits')
    require(retracted==-1 and len(positive)==5,'Unexpected purge/retraction sequence')
    require('G1 Y-85 F1800\nG1 X-105 Y-83 F1800' in start,'Missing dry wipe')
    first=s[end:].split(';LAYER_CHANGE')[1];feed=None;rates=set()
    for line in first.splitlines():
        if line.startswith(('G0 ','G1 ','G2 ','G3 ')):
            d={k:float(v) for k,v in re.findall(r'([XYZEF])([-0-9.]+)',line)}
            feed=d.get('F',feed)
            if d.get('E',0)>0 and ('X' in d or 'Y' in d):rates.add(feed/60)
    require(bool(rates) and rates<={12,15},f'Unexpected first-layer speed: {rates}')
    require('SET_VELOCITY_LIMIT ACCEL=200' in first,'First-layer acceleration changed')
    return dict(file=path.name,sha256=hashlib.sha256(raw).hexdigest(),nozzle=nozzle,
                first_layer_speeds=sorted(rates),estimated_time=(re.search(r'estimated printing time \(normal mode\) = ([^\r\n]+)',s) or [None,'unknown'])[1],
                limitation='Text checks only; does not verify physical nozzle, plate, adhesion, all toolpath geometry, strength or firmware preamble.')

def verified_copy(source,directory):
    source=Path(source);directory=Path(directory)
    if not directory.is_dir():raise ValueError('USB destination must exist; select the mounted drive explicitly')
    dest=directory/source.name
    if dest.exists() and dest.read_bytes()!=source.read_bytes():raise ValueError('Different same-name file already exists; choose a new export name')
    shutil.copy2(source,dest)
    if hashlib.sha256(source.read_bytes()).digest()!=hashlib.sha256(dest.read_bytes()).digest():raise IOError('USB copy hash mismatch')
    return str(dest)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('gcode',type=Path);p.add_argument('--nozzle',choices=SPECS,required=True);p.add_argument('--usb',type=Path)
    a=p.parse_args();result=audit(a.gcode,a.nozzle)
    if a.usb:result['copied_to']=verified_copy(a.gcode,a.usb)
    print(json.dumps(result,indent=2))
