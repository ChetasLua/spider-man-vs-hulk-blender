"""Conform actual native negatives and time the material with one global grade per shot.
The reference is an offline meter. Nothing except bounded RGB/saturation numbers and
unrelated editorial metadata is passed to the VSE. No reference frame enters this cache.
"""
import argparse,sys,os,json,time,hashlib,shutil,re,struct,zlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict,Counter
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'code'))
from measure import index,cv,np,WORK,QA,digest,CUTS
from timing import STAGE,CASES,SHOT,get_curve
from printer_lights import proof
def gaps(nums,first=1,last=3453):
    out=[]
    for i in range(first,last+1):
        if i in nums:continue
        if out and out[-1][1]+1==i:out[-1][1]=i
        else:out.append([i,i])
    return out
def inventory(a):
    catalogue={};entries={};stale=Counter();bad=Counter();conflicts=[]
    def lib(t):
        p=Path('studio/Stages')/(t+'.blend')
        if not p.is_file():return None
        return t,dict(bytes=p.stat().st_size,sha256=digest(p),filename=p.as_posix())
    with ThreadPoolExecutor(5) as pool:
        for o in pool.map(lib,list(CASES)):
            if o:catalogue[o[0]]=o[1]
    # Only final named passes; skip optical and speed tests even if pixels match.
    for u in sorted(Path('work/prints').glob('*/Frames.jsonl')):
        name=u.parent.name
        m=re.fullmatch(r'([A-Za-z0-9]+)_(\d+)_(\d+)(R\d+)?',name)
        if not m:continue
        t=m.group(1);lo,hi=map(int,m.groups()[1:3])
        if t not in catalogue:continue
        if a.only and t not in a.only:continue
        if not set(range(lo,hi+1)).intersection(range(a.start,a.end+1)):continue
        kept={}
        payload=u.read_bytes().splitlines()
        for ix,line in enumerate(payload):
            try:r=json.loads(line)
            except (ValueError,UnicodeError):
                if not a.partial:raise
                print('PENDING SNAPSHOT',u,ix+1,len(payload),len(line),flush=True)
                continue
            n=r['frame']
            if not(a.start<=n<=a.end):continue
            assert lo<=n<=hi and STAGE[n]==t and r['source']==t+'.blend',(u,n)
            assert r['device']=='OPTIX' and r['engine']=='CYCLES' and r['samples']>=12
            assert r['resolution'][0]==3840 and r['resolution'][1] in (1600,1604,1608,2160)
            if r['scene_sha256']!=catalogue[t]['sha256']:
                stale[name]+=1;continue
            kept[n]=dict(r,print=name)
        for n,rec in kept.items():
            v=Path('work/prints')/name/('%04d.png'%n)
            if not v.is_file() or v.stat().st_size!=rec['bytes']:
                bad[name]+=1;continue
            if n in entries:
                conflicts.append([n,entries[n]['print'],name])
                if rec['samples']<entries[n]['samples']:continue
            entries[n]=rec
    holes=gaps(entries,a.start,a.end)
    for n in sorted(entries):
        t=STAGE[n];key=entries[n]['scene'];meta=catalogue[t]
        if 'scene' in meta:assert key==meta['scene']
        meta['scene']=key
    print('PRESS SCAN',len(catalogue),'stages',len(entries),'valid',dict(bad),'invalid',dict(stale),'superseded',flush=True)
    print('GAPS',holes[:60],'DUPLICATE',len(conflicts),flush=True)
    info=dict(active=len(entries),gaps=holes,duplicates=conflicts,stale=stale,errors=bad,stages=catalogue,workers=Counter(r['worker'] for r in entries.values()))
    if not a.partial:
        assert len(catalogue)==34 and len(entries)==3453 and not holes and not conflicts,(holes,conflicts[:10],bad)
        assert all(catalogue[t].get('scene') for t in catalogue)
    return entries,info
def sequence(entries):
    clips=[]
    for f in sorted(entries):
        r=entries[f];dir=r['print']
        if not clips or clips[-1]['name']!=dir or f!=clips[-1]['last']+1:
            clips.append(dict(take=STAGE[f],name=dir,first=f,last=f,count=1,scene_sha256=r['scene_sha256']))
        else:
            clips[-1]['last']=f;clips[-1]['count']+=1
    return clips
def save(p,q):
    f=p.with_suffix('.tmp')
    f.write_text(json.dumps(q,indent=1,ensure_ascii=False,allow_nan=False)+'\n');f.replace(p)
def meter(a):
    stamp=time.monotonic()
    folder=QA/a.label;folder.mkdir(exist_ok=True,parents=True)
    rows,info=inventory(a);clips=sequence(rows)
    info.update(clips=clips,active_frames=len(rows),black=124,fps=[24000,1001])
    save(folder/'Prints.json',info)
    if a.inventory:return
    assert rows
    src=index('Original')
    temp=WORK/(a.label+'_raw.npy')
    proj=np.lib.format.open_memmap(temp,mode='w+',dtype='uint8',shape=(3577,200,480,3))
    local=Path(a.cache) if a.cache else None
    if local:local.mkdir(exist_ok=True,parents=True)
    def get(n):
        row=rows[n];name=row['print'];p=Path('work/prints')/name/('%04d.png'%n)
        blob=p.read_bytes()
        if len(blob)!=row['bytes'] or blob[12:16]!=b'IHDR' or blob[-8:-4]!=b'IEND':raise ValueError(str(p))
        row['png_sha256']=hashlib.sha256(blob).hexdigest()
        raw=cv.imdecode(np.frombuffer(blob,dtype='u1'),cv.IMREAD_COLOR)
        h,w=raw.shape[:2]
        if [w,h]!=row['resolution']:raise ValueError('Resolution: '+str(p))
        proxy=cv.resize(raw[(h-1600)//2:(h+1600)//2],(480,200),interpolation=cv.INTER_AREA)
        proj[n-1]=proxy
        row['proxy_luma']=round(float(cv.cvtColor(proxy,cv.COLOR_BGR2GRAY).mean()),3)
        if local:
            cp=local/name/p.name;cp.parent.mkdir(parents=True,exist_ok=True)
            cp.write_bytes(blob)
        return n
    with ThreadPoolExecutor(a.jobs) as pool:
        for i,f in enumerate(pool.map(get,sorted(rows)),1):
            if i%150==1 or i==len(rows):
                print('PREPARE',i,len(rows),f,round(time.monotonic()-stamp,1),flush=True)
    proj.flush()
    active=defaultdict(list)
    for n in sorted(rows):active[SHOT[n]].append(n)
    tunes={};checks={}
    for i,frames in active.items():
        start=get_curve(i,frames,src,proj)
        result,notes=proof(i,start,src,proj,frames)
        tunes[str(i)]=result;checks[str(i)]=notes
    if not a.partial:assert len(tunes)==69
    report=dict(method='One exposure/colour curve (bounded slopes, no local masks) and saturation setting per shot, evaluated against held-out frames within the shot. No image data in the grade.',shots=tunes)
    save(folder/'Trim.json',report)
    save(folder/'PrinterNotes.json',dict(method='Non-spatial 1D RGB curve trials, 480x200 proxy, display RGB only. Final comparison uses the decoded MP4.',shots=checks))
    (folder/'Ledger.jsonl').write_text(''.join(json.dumps(rows[n],ensure_ascii=False)+'\n' for n in sorted(rows)))
    totals=dict(samples=Counter(str(v['samples']) for v in rows.values()),workers=Counter(str(v['worker']) for v in rows.values()),gpu_frame_seconds=round(sum(v['seconds'] for v in rows.values()),2),bytes=sum(v['bytes'] for v in rows.values()),casts=Counter(x['selection'] for x in tunes.values()))
    save(folder/'CameraReport.json',totals)
    print('TIMED',len(rows),len(tunes),totals,'took',round(time.monotonic()-stamp,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--label',default='Press');p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=3453);p.add_argument('--only',nargs='+')
    p.add_argument('--inventory',action='store_true');p.add_argument('--partial',action='store_true')
    p.add_argument('--cache',default='')
    a=p.parse_args();meter(a)
