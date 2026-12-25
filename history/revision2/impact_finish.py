"""Negative check / final practical-light and debris trims after the generic metering pass.
Use on the approved Gravity stage after lab.py --mode final only. Unit: metres, Watts."""
from pathlib import Path
import sys,bpy,hashlib,json,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import openfile, publish, audit, CASES, atomic
from movement import rail
name='Gravity'
folder=Path('work/unused/Arc19');folder.mkdir(parents=True,exist_ok=True)
file=Path('studio/Remaster/Gravity.blend');log=Path('critique/Build/Gravity.json')
for src in [file,log]:
    if not (folder/src.name).exists():shutil.copyfile(src,folder/src.name)
report=json.loads((folder/log.name).read_text())
stage=openfile(folder/file.name)
audit(stage)
def get(label):return next(o for o in stage.objects if ' '.join(o.name.split())==label)
coil=get('Coil / spill').data
ad=coil.animation_data
print('CHANNEL',[(a.data_path,len(a.keyframe_points)) for a in ad.action.fcurves] if ad.action else [],[a.data_path for a in ad.drivers],flush=True)
lights={f:round(rail(f,[(2292,29.7),(2295,43.8),(2299,61.7),(2303,57.),(2305,39.),(2306,24.),(2307,16.),(2308,8.25),(2309,13.4),(2310,2125.)])[0],5) for f in range(2292,2311)}
if any(a.data_path=='energy' for a in ad.drivers):
    prior={}
    for f in range(2188,2342):
        stage.frame_set(f);prior[f]=coil.energy
    coil.driver_remove('energy')
    for f,v in prior.items():
        coil.energy=v;coil.keyframe_insert('energy',frame=f)
for ch in ad.action.fcurves:
    if ch.data_path=='energy':
        for k in ch.keyframe_points:
            if 2291.0001<k.co.x<2310.999:
                k.co.y=lights[round(k.co.x)]
        ch.update()
for f,v in lights.items():
    coil.energy=v;coil.keyframe_insert('energy',frame=f)
# Rapid discharge AFTER the fist has made contact, not on the approach.
coil.energy=13.4
coil.keyframe_insert('energy',frame=2309.21)
coil.energy=2125.
coil.keyframe_insert('energy',frame=2309.82)
for ch in ad.action.fcurves:
    if ch.data_path=='energy':
        for k in ch.keyframe_points:
            if 2291<=k.co.x<=2310:k.interpolation='LINEAR'
        ch.update()
for tag,ramp in [('Air / concussion',4.9),('A2 · Arc / ram pocket',2.08)]:
    o=next((o for o in stage.objects if ' '.join(o.name.split())==tag),None)
    if not o:continue
    for f,w in ((2308,1.),(2309,1.26),(2309.21,1.26),(2309.84,ramp),(2310,ramp),(2311,1.)):
        o.delta_scale=(w,w,w);o.keyframe_insert('delta_scale',frame=f)
    print('FLASH',tag,ramp,flush=True)
for o in stage.objects:
    if o.type=='CURVE' and ' '.join(o.name.split()).startswith('Plasma / 2309'):
        r=o.data.bevel_depth
        for f,w in ((2308,1.),(2309,1.),(2309.33,1.),(2310,2.21),(2311,1.)):
            o.data.bevel_depth=r*w;o.data.keyframe_insert('bevel_depth',frame=f)
slab=get('Sheared slab / 03')
slab.delta_location.x+=1.72;slab.delta_location.z+=.52
slab.delta_scale*=.93
for f,v in lights.items():
    stage.frame_set(f)
    assert abs(coil.energy-v)<.01,(f,coil.energy,v)
stage['Impact practical']='New falloff at contact; occluding third slab deflected right'
report['changes']['impact_finish']=dict(watts=lights,slab03_delta_m=[1.72,0,.52],slab_scale=.93)
publish(stage,CASES[name],file)
scene=openfile(file)
report['reopen']=audit(scene)
scene.frame_set(2309);print('POWER CHECK',getattr(next(o for o in scene.objects if ' '.join(o.name.split())=='Coil / spill').data,'energy'),flush=True)
report['bytes']=file.stat().st_size;report['sha256']=hashlib.sha256(file.read_bytes()).hexdigest()
atomic(log,report)
print('FINISHED_NEGATIVE',name,report['bytes'],flush=True)
