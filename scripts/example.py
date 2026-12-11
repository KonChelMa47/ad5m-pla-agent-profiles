"""Generate an original 20 x 20 x 4 mm commissioning coupon (not an external model)."""
from pathlib import Path
import json
import trimesh
out=Path('out');out.mkdir(exist_ok=True)
trimesh.creation.box(extents=[20,20,4]).export(out/'coupon.stl')
(out/'layout.json').write_text(json.dumps([{'file':'coupon.stl','xy':[0,0],'rotate':[0,0,0]}],indent=2))
print('Created out/coupon.stl and out/layout.json')
