"""Generate original override presets; vendor base profiles stay in the slicer."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
SPECS = {
    '0.25': dict(layer=.12, first=.14, width=.30, top=.28, flow=3, outer=35, inner=55, purge_z=.14, purge_scale=.21, base='0.12'),
    '0.4': dict(layer=.20, first=.20, width=.45, top=.42, flow=8, outer=50, inner=80, purge_z=.20, purge_scale=.45, base='0.20'),
    '0.6': dict(layer=.36, first=.24, width=.80, top=.65, flow=16, outer=65, inner=100, purge_z=.25, purge_scale=1, base='0.30'),
}

def start_code(n):
    s = SPECS[n]; k = s['purge_scale']
    return f''' ; AD5M_AGENT_HIGH_PARK_V1 nozzle={n}
; Stock AD5M firmware must perform homing/preparation before this file.
M104 S150
M190 S[bed_temperature_initial_layer_single]
G90
M83
G1 Z10 F1200
G1 X-108 Y-108 F6000
M109 S180
G1 E-1.0 F1200
M109 S[nozzle_temperature_initial_layer]
G1 Z{s['purge_z']} F600
; Restore 1 mm retract while moving, never stationary positive extrusion
G1 X-88 E{1 + 1.45*k:.5f} F600
G1 X-28 E{4.35*k:.5f} F1200
G1 Y-107 F1200
G1 X-108 E{5.8*k:.5f} F1200
G1 Y-28 E{5.7*k:.5f} F1200
G1 X-107 F1200
G1 Y-105 E{5.6*k:.5f} F1200
; Dry wipe then leave the purge track
G1 Y-85 F1800
G1 X-105 Y-83 F1800
G1 Z0.65 F600
G92 E0'''.strip()

def presets(n):
    s = SPECS[n]; machine = f'AD5M Agent PLA {n} nozzle'
    process = f'AD5M Agent steady {n}'
    filament = f'AD5M Agent PLA {n}'
    def preset(kind, name, parent, values):
        return dict(type=kind, name=name, inherits=parent, **{'from':'User'}, instantiation='true', version='2.2.0.0', **values)
    m = preset('machine', machine, f'Flashforge Adventurer 5M {n} Nozzle', {
        'nozzle_diameter':[n], 'printer_variant':n,
        'machine_start_gcode':start_code(n), 'gcode_flavor':'klipper',
        'use_relative_e_distances':'1', 'default_print_profile':process,
        'default_filament_profile':[filament], 'printer_settings_id':machine,
        'printer_notes':'Stock AD5M only. High-park startup requires firmware homing. See repository validation status.',
    })
    values = dict(layer_height=str(s['layer']), initial_layer_print_height=str(s['first']),
        wall_loops='3', top_shell_layers='5', bottom_shell_layers='5', sparse_infill_density='30%',
        sparse_infill_pattern='gyroid', brim_type='no_brim', brim_width='0', skirt_loops='0', enable_support='0',
        initial_layer_speed='12', initial_layer_infill_speed='15', initial_layer_acceleration='200',
        outer_wall_speed=str(s['outer']), inner_wall_speed=str(s['inner']),
        sparse_infill_speed=str(min(120,s['inner']+20)), internal_solid_infill_speed=str(s['inner']),
        top_surface_speed=str(min(50,s['outer'])), gap_infill_speed=str(min(45,s['outer'])),
        bridge_speed='25', internal_bridge_speed='30', travel_speed='180',
        default_acceleration='3500', outer_wall_acceleration='2000', inner_wall_acceleration='3500',
        sparse_infill_acceleration='3500', internal_solid_infill_acceleration='3000',
        top_surface_acceleration='1800', travel_acceleration='3500', infill_wall_overlap='25%',
        reduce_infill_retraction='0', wall_generator='arachne', small_perimeter_speed='60%',
        print_settings_id=process, compatible_printers=[machine], post_process='')
    for key in ['line_width','initial_layer_line_width','outer_wall_line_width','inner_wall_line_width',
                'sparse_infill_line_width','internal_solid_infill_line_width']:
        values[key] = str(s['width'])
    values.update(top_surface_line_width=str(s['top']), support_line_width=str(s['top']))
    p = preset('process',process,f"{s['base']}mm Standard @Flashforge AD5M {n} Nozzle",values)
    f = preset('filament',filament,'Flashforge PLA Basic',dict(
        compatible_printers=[machine], filament_settings_id=[filament],
        nozzle_temperature=['225'],nozzle_temperature_initial_layer=['225'],
        textured_plate_temp=['65'],textured_plate_temp_initial_layer=['65'],
        filament_max_volumetric_speed=[str(s['flow'])], additional_cooling_fan_speed=['0'],
        close_fan_the_first_x_layers=['5'],full_fan_speed_layer=['9']))
    return {'machine':m,'process':p,'filament':f}

def generate():
    for n in SPECS:
        folder=ROOT/'profiles'/n;folder.mkdir(parents=True,exist_ok=True)
        for kind, p in presets(n).items():
            (folder/f'{kind}.json').write_text(json.dumps(p,indent=2)+'\n',encoding='utf-8')
        (folder/'start.gcode').write_text(start_code(n)+'\n',encoding='utf-8')
if __name__=='__main__': generate()
