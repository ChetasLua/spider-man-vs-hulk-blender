"""Proofs from the native cameras. Example -- B:2687:1450:12 or -- --hall A:2687:1344:12"""
from pathlib import Path
import sys,bpy
home=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:];s=bpy.context.scene
if '--hall' in args:
    with bpy.data.libraries.load(str(home.parent/'Breach/Breach.blend'),link=True) as (a,b):
        assert 'Breach' in a.collections
        b.collections=['Breach']
    s.collection.children.link(b.collections[0])
    bpy.data.collections['02   /   Neutral set'].hide_render=True
s.render.threads_mode='FIXED';s.render.threads=3
s.render.use_motion_blur='--motion' in args;s.render.motion_blur_shutter=.33
s.cycles.device='CPU';s.cycles.use_denoising='--raw' not in args
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
for item in args:
    if item.startswith('--'):continue
    p=item.split(':');key,frame=p[:2];w=int(p[2]) if len(p)>2 else 960
    n=int(p[3]) if len(p)>3 else 4
    name=p[4] if len(p)>4 else 'scratch/'+key+frame
    s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(key+' •'))
    s.frame_set(int(frame))
    s.render.resolution_x=w;s.render.resolution_y=round(w*402/960)
    s.cycles.samples=n;s.cycles.use_adaptive_sampling=n>12
    s.render.filepath=str(home/(name+'.png'))
    bpy.ops.render.render(write_still=True)
