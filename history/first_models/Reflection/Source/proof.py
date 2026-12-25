"""Run on the re-opened project. Arguments: output stem, scene prefix, frame, percent, samples."""
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
tag,prefix,frame,pct,samples=sys.argv[sys.argv.index('--')+1:][:5]
s=next(c for c in bpy.data.scenes if c.name.startswith(prefix+' '))
bpy.context.window.scene=s;s.frame_set(int(frame))
s.render.resolution_percentage=int(pct);s.cycles.samples=int(samples);s.cycles.device='CPU'
s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=int(samples)>3
s.render.threads_mode='FIXED';s.render.threads=3
s.render.filepath=str(ROOT/(tag+'.png'))
bpy.context.view_layer.update()
bpy.ops.render.render(scene=s.name,write_still=True)
