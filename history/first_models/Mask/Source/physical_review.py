"""Reopen physical setup for native sampled proofs (three CPU threads)."""
import bpy,sys,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--frames',nargs='+',type=int);p.add_argument('--pct',type=int,default=25)
p.add_argument('--samples',type=int,default=8);p.add_argument('--out',default='Review/Physical')
p.add_argument('--no-blur',action='store_true');p.add_argument('--no-dof',action='store_true')
p.add_argument('--fast',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.context.scene
s.render.resolution_percentage=a.pct;s.render.use_motion_blur=not a.no_blur
s.cycles.samples=a.samples;s.cycles.device='CPU';s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=a.samples>1
s.render.threads_mode='FIXED';s.render.threads=3
if a.fast:
 s.render.use_simplify=True;s.render.simplify_subdivision_render=0;s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1
 s.cycles.glossy_bounces=1;s.cycles.transparent_max_bounces=3
if a.no_dof:s.camera.data.dof.use_dof=False
for f in a.frames:
 s.frame_set(f);bpy.context.view_layer.update()
 s.render.filepath=str(ROOT/(a.out+'-%04d.png'%f))
 print('REVIEW',s.name,s.camera.name,f,flush=True)
 bpy.ops.render.render(scene=s.name,write_still=True)
