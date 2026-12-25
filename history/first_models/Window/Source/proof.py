"""Render the native room or a non-persistent composition test with the sister asset when requested."""
import bpy,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=bpy.context.scene
args=sys.argv[sys.argv.index('--proof')+1:] if '--proof' in sys.argv else ['Review/Window',85,50,8,'W']
tag,frame,pct,n,which=args[:5]
s.frame_set(int(frame))
s.render.resolution_percentage=int(pct);s.cycles.samples=int(n)
s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=int(n)>=4
s.render.threads_mode='FIXED';s.render.threads=3;s.cycles.device='CPU'
s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(which+' •'))
s.render.filepath=str(ROOT/(tag+'.png'))
if '--cast' in args:
 path=ROOT.parent/'Standoff'/'Standoff.blend'
 if not path.exists():raise FileNotFoundError('Sibling Standoff scene required only for --cast: '+str(path))
 with bpy.data.libraries.load(str(path),link=True) as (src,dst):
  dst.collections=[name for name in src.collections if name in ('01   /   Spider-Man','02   /   Hulk')]
 for obj in dst.collections:s.collection.children.link(obj)
 s.frame_set(int(frame))
bpy.ops.render.render(write_still=True)

