"""Render a verified standalone scene via Cycles / OptiX. All files are relative to the revision3 root."""
from pathlib import Path
import time,sys,json,os,argparse,struct,hashlib,math
import bpy,numpy as np
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'code'))
from lab import lampconfig,openfile,audit,CASES,blocks
def ok(file,w,h):
    if not file.is_file() or file.stat().st_size<100:return False
    with file.open('rb') as r:
        b=r.read(24);r.seek(-12,2)
        return b[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',b[16:24])==(w,h) and r.read(12)[4:8]==b'IEND'
def run():
    pa=argparse.ArgumentParser()
    pa.add_argument('--take',required=True);pa.add_argument('--name',required=True)
    pa.add_argument('--start',type=int);pa.add_argument('--last',type=int)
    pa.add_argument('--samples',type=int,default=8);pa.add_argument('--threads',type=int,default=10)
    pa.add_argument('--stop',type=int,default=0)
    pa.add_argument('--only',type=int,nargs='+');pa.add_argument('--force',action='store_true')
    pa.add_argument('--quality',choices=['full','fast'],default='full')
    pa.add_argument('--worker',type=int,default=0)
    a=pa.parse_args(sys.argv[sys.argv.index('--')+1:])
    c=CASES[a.take];file=Path('studio/Stages')/(a.take+'.blend')
    folder=Path('work/prints')/a.name;folder.mkdir(exist_ok=True,parents=True)
    sha=hashlib.sha256(file.read_bytes()).hexdigest()
    s=openfile(file);q=audit(s)
    assert s['Take ID']==a.take
    hard=lampconfig(s,a.samples,a.threads,100)
    r=s.render;cy=s.cycles
    r.image_settings.compression=0
    if a.quality=='full':
        cy.adaptive_threshold=.012;cy.adaptive_min_samples=min(8,a.samples)
    assert r.resolution_percentage==100 and r.engine=='CYCLES' and cy.device=='GPU'
    if a.quality=='fast' and a.take not in ('End','Reflection'):
        cy.glossy_bounces=1;cy.max_bounces=2;cy.diffuse_bounces=1;cy.use_adaptive_sampling=False
        cy.denoising_quality='BALANCED'
    else:cy.denoising_quality='HIGH'
    w,h=r.resolution_x,r.resolution_y;assert w==3840 and h in (1600,1604,1608,2160)
    numbers=a.only or list(range(a.start or c['start'],(a.last or c['end'])+1))
    allowed={f for _,l,u,_ in blocks(c) for f in range(l,u+1)}
    numbers=[t for t in numbers if t in allowed];assert numbers and len(numbers)==len(set(numbers))
    print('DEVICE',a.worker,a.take,hard,q['vertices'],s.camera.name,w,h,a.samples,flush=True)
    ledger=folder/'Frames.jsonl'
    old={x['frame']:x for x in (json.loads(i) for i in ledger.read_text().splitlines())} if ledger.is_file() else {}
    times=[]
    for idx,n in enumerate(numbers):
        t=time.monotonic()
        if a.stop and time.time()+max(16,max(times[-4:] or [12])*1.4)>=a.stop:
            print('LIMIT',a.name,n,flush=True);return
        dst=folder/('%04d.png'%n)
        if not a.force and n in old and old[n].get('scene_sha256')==sha and ok(dst,w,h):continue
        temp=dst.with_name('.stage-%s-%s.png'%(n,os.getpid()))
        s.frame_set(n);bpy.context.view_layer.update()
        r.filepath=str(temp.resolve())
        result=bpy.ops.render.render(scene=s.name,write_still=True)
        assert 'FINISHED' in result and ok(temp,w,h),(n,temp)
        temp.replace(dst)
        dt=round(time.monotonic()-t,3);times.append(dt)
        record=dict(frame=n,scene=s.name,source=file.name,name=s.camera.name,scene_sha256=sha,worker=a.worker,version=bpy.app.version_string,hardware=hard,
          engine='CYCLES',device='OPTIX',samples=cy.samples,bounces=cy.max_bounces,shutter=round(r.motion_blur_shutter,5) if r.use_motion_blur else 0.,
          denoise=cy.denoising_quality,lens=round(s.camera.data.lens,4),resolution=[w,h],seconds=dt,bytes=dst.stat().st_size)
        with ledger.open('a') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
        print('CYCLES_OK',a.name,n,dt,round(sum(times)/len(times),2),flush=True)
    print('TAKE_FINISHED',a.name,len(numbers),round(sum(times),2),flush=True)
if __name__=='__main__':run()
