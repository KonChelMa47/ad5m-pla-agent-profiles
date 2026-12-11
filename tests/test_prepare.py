import sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare import build, q

class LayoutChecks(unittest.TestCase):
    def test_two_objects_and_rejected_layouts(self):
        with tempfile.TemporaryDirectory() as d, patch('prepare.settings',return_value={}):
            root=Path(d); mesh=root/'cube.stl'
            trimesh.creation.box(extents=[20,20,4]).export(mesh)
            items=[{'file':str(mesh),'xy':[-20,0]},{'file':str(mesh),'xy':[20,0]}]
            report=build(root,'0.6',items,root/'pair.3mf')
            self.assertEqual(len(report),2)
            self.assertAlmostEqual(report[0]['bed_contact_mm2'],400)
            with zipfile.ZipFile(root/'pair.3mf') as z:
                tree=ET.fromstring(z.read('3D/3dmodel.model'))
                self.assertEqual(len(tree.find(q('build'))),2)
            for xy in [[0,0],[100,0]]:
                with self.assertRaises(ValueError):
                    build(root,'0.6',[{'file':str(mesh),'xy':[0,0]},{'file':str(mesh),'xy':xy}],root/'bad.3mf')

if __name__=='__main__':unittest.main()
