"""Render a small number of stills from the saved, self-contained scene; no file is resaved."""
import bpy,sys,time
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from forge import render
task=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
full='--full' in task
which=[int(a) for a in task if a.isdigit()]
for i,frame,name,pct,samples in [
    (4,1105,'GX04_Floor',40,3),
    (1,1105,'GX01_Brass',48,3),
    (2,2604,'GX02_Charge',48,3),
    (3,1155,'GX03_Receive',44,3),
    (5,1138,'GX05_Loaded',25,3),
    (6,1147,'GX06_Flight',25,4)]:
    if which and i not in which:continue
    key='01 |' if i>=4 else '02 |'
    scene=next(s for s in bpy.data.scenes if s.name.startswith(key))
    original_samples=scene.cycles.samples
    if not full:scene.cycles.samples=samples
    print('GX proof',frame,pct if not full else 100,'percent',scene.cycles.samples,'samples',flush=True)
    render(scene,name,frame,100 if full else pct)
    scene.cycles.samples=original_samples

