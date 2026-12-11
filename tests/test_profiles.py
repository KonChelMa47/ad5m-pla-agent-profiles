from pathlib import Path
import sys,tempfile,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from profiles import SPECS,presets,start_code
from audit import audit,verified_copy

def fixture(n):
    spec=SPECS[n]
    return ('; nozzle_diameter = '+n+'\n; filament_type = PLA\n; brim_type = no_brim\n'
            f"; layer_height = {spec['layer']}\n; initial_layer_print_height = {spec['first']}\n"
            '; EXECUTABLE_BLOCK_START\n'+start_code(n).replace('[bed_temperature_initial_layer_single]','65').replace('[nozzle_temperature_initial_layer]','225')+
            '\n;LAYER_CHANGE\nSET_VELOCITY_LIMIT ACCEL=200\nG1 X0 Y0 F720\nG1 X10 E1\n'
            ';LAYER_CHANGE\nM104 S0\n; EXECUTABLE_BLOCK_END\n')

class Checks(unittest.TestCase):
    def test_generated_presets_match(self):
        root=Path(__file__).resolve().parents[1]
        for n in SPECS:
            for kind,d in presets(n).items():self.assertEqual(json.loads((root/'profiles'/n/f'{kind}.json').read_text()),d)
    def test_all_nozzles_and_usb(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);usb=root/'usb';usb.mkdir()
            for n in SPECS:
                p=root/f'{n}.gcode';p.write_text(fixture(n));self.assertEqual(audit(p,n)['nozzle'],n)
                self.assertEqual(Path(verified_copy(p,usb)).read_bytes(),p.read_bytes())
    def test_rejects_bad_startups(self):
        cases=[('G1 Z10','G1 Z0.6'),('G1 X-88 E','G1 E'),('M109 S180','M109 S150'),
               ('; nozzle_diameter = 0.6','; nozzle_diameter = 0.4'),('M104 S0','M104 S225'),
               ('; EXECUTABLE_BLOCK_END','; truncated'),('F720','F7200')]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.gcode'
            for a,b in cases:
                with self.subTest(mutation=a):
                    p.write_text(fixture('0.6').replace(a,b))
                    with self.assertRaises(ValueError):audit(p,'0.6')
    def test_refuses_different_usb_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'usb').mkdir();(r/'x.gcode').write_text('new');(r/'usb/x.gcode').write_text('old')
            with self.assertRaises(ValueError):verified_copy(r/'x.gcode',r/'usb')
if __name__=='__main__':unittest.main()
