"""Optional registration previews from a rebuilt native scene. Invoke with -- 25 or -- 50."""
import bpy,sys,os
from pathlib import Path
s=bpy.context.scene
folder=Path(__file__).resolve().parent/'study'
folder.mkdir(exist_ok=True)
pct=int(sys.argv[sys.argv.index('--')+1])
assert pct in (25,50)
s.render.resolution_percentage=pct
s.render.use_persistent_data=True
s.cycles.samples=4 if pct==25 else 2
s.cycles.pixel_filter_type='BLACKMAN_HARRIS'
for idx in range(1959,1985):
 s.frame_set(idx)
 s.render.filepath=str(folder/('capture_%d_%d.png'%(idx,pct)))
 bpy.ops.render.render(write_still=True)

