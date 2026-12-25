"""Portrait pickup. Reopen the self-contained performance stage, audit all sources,
then use the OptiX device. A matching 2160 or scope gate is fitted by Blender."""
import bpy,sys,os,json,time,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];os.chdir(root);sys.path.insert(0,str(root/'code'))
from isolation import audit
from lab import lampconfig
d=Path('critique/Alternates');dest=d/'Performance.blend'
out=Path('/tmp/Portrait66');out.mkdir(exist_ok=True)
rec=json.loads((d/'Performance.json').read_text())
assert hashlib.sha256(dest.read_bytes()).hexdigest()==rec['sha256']
bpy.ops.wm.open_mainfile(filepath=str(dest.resolve()),load_ui=False,use_scripts=False)
sc=bpy.context.scene;assert sc.get('Closeup') and sc.frame_start==3132 and sc.frame_end==3187
print('PICKUP',sc.render.resolution_x,sc.render.resolution_y,sc.name,sc.render.use_border,sc.render.use_crop_to_border,flush=True)
assert sc.render.resolution_x==3840 and sc.render.resolution_y==2160 and not sc.render.use_crop_to_border
rec['audit']=audit(sc)
st=sys.argv.index('--');stop=int(sys.argv[st+1]);spp=int(sys.argv[st+2])
rec['gpu']=lampconfig(sc,spp,12,100);rec['samples']=spp;rec['frames']=[]
tic=time.time()
for f in range(3132,3188):
    if time.time()>stop:raise RuntimeError('Budget stop')
    sc.frame_set(f);file=out/('%04d.png'%f);sc.render.filepath=str(file.resolve())
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    assert file.stat().st_size>40000
    rec['frames'].append({'frame':f,'elapsed':round(time.time()-tic,2),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
    print('FACE',f,round(time.time()-tic,2),flush=True)
(d/'Performance_4K.json').write_text(json.dumps(rec,indent=1))
print('FACE_DONE',len(rec['frames']),rec['gpu'],flush=True)
