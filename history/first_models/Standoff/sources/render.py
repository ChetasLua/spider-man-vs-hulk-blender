"""Render a few independent native camera proofs. Example: -P sources/render.py -- A:85 B:85."""
from pathlib import Path
import sys,bpy
ROOT=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:];s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=3
for item in args:
    parts=item.split(':')
    key,fn=parts[:2];width=int(parts[2]) if len(parts)>2 else 1080
    nsamp=int(parts[3]) if len(parts)>3 else 7
    name=parts[4] if len(parts)>4 else f'scratch/{key}{fn}'
    camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(key+' •'))
    s.camera=camera;s.frame_set(int(fn))
    s.render.resolution_x=width;s.render.resolution_y=round(width*(402/960 if key=='F' else 9/16))
    s.cycles.samples=nsamp;s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=nsamp>10
    s.render.filepath=str(ROOT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
