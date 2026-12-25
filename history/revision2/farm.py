"""Finite rolling render queue. Run from this project with the system Python on the GPU host.
No credentials, media transfers, account access, or rental controls. Primary cinema assets
are always traceable to a reopened standalone Blender stage.
"""
from pathlib import Path
import os,sys,subprocess,traceback,hashlib,shutil,math,json,time,argparse,struct,threading
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
CASES=json.loads(Path('code/cases.json').read_text());STEPS=json.loads(Path('code/cut.json').read_text())
PARTS={e['name']:{'first':e['first'],'last':e['last'],'take':next(k for k,c in CASES.items() if e['name'] in c['clips'])} for e in STEPS}
BLENDER=os.environ.get('BLENDER','/tmp/blender-4.5.9-linux-x64/blender')
TARGET=Path('delivery/Native');TARGET.mkdir(parents=True,exist_ok=True)
def log(*q):print(time.strftime('%H:%M:%S',time.gmtime()),*q,flush=True)
def blender(script,args,fn,threads=9):
    log('START',script,fn)
    fn=Path(fn);fn.parent.mkdir(parents=True,exist_ok=True)
    opts=[BLENDER,'-b','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','-t',str(threads),'-P','code/'+script+'.py','--']
    with fn.open('w') as f:
        ret=subprocess.call(opts+list(map(str,args)),stdout=f,stderr=subprocess.STDOUT)
    if ret:raise RuntimeError((script,fn,ret,fn.read_text(errors='replace')[-660:]))
def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as z:
        for b in iter(lambda:z.read(2**20),b''):h.update(b)
    return h.hexdigest()
def rates():
    for name,e in PARTS.items():
        p=Path('state/rates')/(name+'.jsonl')
        a=[json.loads(t) for t in p.read_text().splitlines() if t.strip()]
        b=sorted(r['seconds'] for r in a)
        print(name,'n',len(b),'spp',a[0]['samples'],'gate',a[0]['resolution'][-1],str(a[0]['hardware'][0])[7:11],'median',round(b[len(b)//2],2),'total',round(sum(b)),flush=True)
def handle(source,name):
    if source in PARTS and name==source:return PARTS[source]
    if source in PARTS:return PARTS[source]
    if source in CASES:
        if source=='Aftershock':raise ValueError('Use Cornered and Counter separately')
        return dict(first=CASES[source]['start'],last=CASES[source]['end'],take=source)
    raise ValueError(source)
def scan(source,name,f,l):
    job=handle(source,name);start=f or job['first'];last=l or job['last'];take=job['take']
    assert job['first']<=start<=last<=job['last']
    return dict(take=take,name=name,first=start,last=last,count=last-start+1)
def verify_pngs(t):
    path=Path('work/prints')/t['name'];rows={}
    for s in (path/'Frames.jsonl').read_text().splitlines():
        r=json.loads(s)
        if t['first']<=r['frame']<=t['last']:rows[r['frame']]=r
    assert sorted(rows)==list(range(t['first'],t['last']+1)),(path,len(rows),t['first'],t['last'])
    assert len(set(r['scene_sha256'] for r in rows.values()))==1
    size=rows[t['first']]['resolution'];assert size[0]==3840
    for f,r in rows.items():
        p=path/('%04d.png'%f)
        assert r['resolution']==size and r['engine']=='CYCLES' and r['device']=='OPTIX'
        assert p.stat().st_size==r['bytes'] and p.stat().st_size>100
    return rows,size
def package(t,quick=False):
    import cv2 as cv,numpy as np
    cv.setNumThreads(1)
    rows,size=verify_pngs(t)
    name=t['name'];folder=Path('work/prints')/name;dest=TARGET/(name+'.mp4')
    out=TARGET/name;out.mkdir(exist_ok=True,parents=True)
    high='HIGH' if quick else 'PERC_LOSSLESS'
    blender('encode',['--frames',t['count'],'--start',t['first'],'--source',str(folder),'--out',str(dest),'--quality',high,'--preset','REALTIME','--size',*size],Path('work/encode')/(name+'.log'),4)
    cap=cv.VideoCapture(str(dest))
    prop=[cap.get(z) for z in (3,4,7,5)]
    assert prop[:3]==[3840,2160,t['count']] and abs(prop[3]-24000/1001)<.0001,prop
    cap.release()
    shots=json.load(open('analysis/shots.json'))[:69]
    checks=sorted(set([t['first'],t['last'],(t['first']+t['last'])//2]+[q['hero'] for q in shots if t['first']<=q['hero']<=t['last']]))
    peaks=[]
    for n in checks:
        src=folder/('%04d.png'%n)
        im=cv.imread(str(src),cv.IMREAD_REDUCED_COLOR_4);assert im is not None
        peak=float(im.max());peaks.append(peak)
        cv.imwrite(str(out/('%04d.jpg'%n)),im,[1,95])
    receipt={**t,'samples':sorted(set(k['samples'] for k in rows.values())),'duration_render':round(sum(k['seconds'] for k in rows.values()),3),'output':dest.name,'scene_sha256':rows[t['first']]['scene_sha256'],'sha256':digest(dest),'bytes':dest.stat().st_size,'format':'H.264 video only, 3840x2160, 24000/1001, Blender 4.5 VSE','quality':high,'proofs':checks,'proof_peaks':peaks}
    (out/'Frames.jsonl').write_text(''.join(json.dumps(rows[f],ensure_ascii=False)+'\n' for f in sorted(rows)))
    tmp=out/'Print.tmp';tmp.write_text(json.dumps(receipt,indent=2));tmp.replace(out/'Print.json')
    log('PACKED',name,t['count'],dest.stat().st_size,min(peaks))
def spec(text):
    seq=text.split(':');k=seq[0].split('@');src=k[0];name=k[-1]
    t=scan(src,name,int(seq[2]) if len(seq)>2 else 0,int(seq[3]) if len(seq)>3 else 0)
    return t,int(seq[1]) if len(seq)>1 else 8,seq[4] if len(seq)>4 else 'full'
def run(a):
    pool=ThreadPoolExecutor(max_workers=1);jobs=[];bad=[]
    for x in a.jobs:
        t,n,level=spec(x);name=t['name'];file=Path('studio/Remaster')/(t['take']+'.blend')
        if a.deadline and time.time()>a.deadline-24:log('CUTOFF',x);break
        if (TARGET/name/'Print.json').exists() and not a.force:log('DELIVERED',x);continue
        try:
            if not a.pack_only:
                args=['--name',name,'--take',t['take'],'--start',t['first'],'--last',t['last'],'--threads',a.threads,'--samples',n,'--worker',a.worker,'--quality',level,'--stop',a.deadline]
                if a.force:args+=['--force']
                blender('render',args,Path('work/render')/(name+'.log'),a.threads)
                log('RENDERED',name)
            if not a.raw_only:jobs.append((name,pool.submit(package,t,a.quick)))
        except Exception as e:
            log('ISSUE',name,str(e)[:700]);bad.append(name)
    for name,r in jobs:
        try:r.result()
        except Exception:
            traceback.print_exc();bad.append(name)
    pool.shutdown(wait=True);log('UNIT COMPLETE',a.worker,'issues',bad)
    if bad:raise SystemExit(1)
if __name__=='__main__':
    if '--rates' in sys.argv:rates();raise SystemExit()
    p=argparse.ArgumentParser()
    p.add_argument('--worker',type=int,default=0);p.add_argument('--deadline',type=int,default=0);p.add_argument('--threads',type=int,default=10)
    p.add_argument('--quick',action='store_true');p.add_argument('--pack-only',action='store_true');p.add_argument('--force',action='store_true')
    p.add_argument('--raw-only',action='store_true');p.add_argument('jobs',nargs='+')
    run(p.parse_args())
