"""Release control and photochemical timing desk. Checks each 4K render receipt against
the *current* physical stage SHA, excluding obsolete prints. Metering receives 1-D
histograms only. It can adjust a fixed RGB transfer curve and saturation per camera cut,
not pixels, masks, locations, silhouette or image content. All work runs on the host of the GPU.
"""
import os,json,sys,hashlib,argparse,time,math,shutil
from pathlib import Path
from collections import defaultdict
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from measure import CUTS,WORK,QA,ROOT,index,movie,digest,cv
from scipy.optimize import lsq_linear
CASES=json.load(open('code/cases.json'));CUT=json.load(open('code/cut.json'))
CONFORM={k:n for n,c in CASES.items() for k in c['clips']}
STAGE={i:CONFORM[c['name']] for c in CUT for i in range(c['first'],c['last']+1)}
SHOT={i:q['id'] for q in CUTS for i in range(q['start'],q['end']+1)}
X=np.array([0.,.035,.086,.168,.292,.438,.601,.775,.912,1.])
def verify(allow_gaps=False):
    current={};clips=[];old=[];rows={};source=Path('delivery/Native')
    for name in CASES:
        z=json.load(open('critique/Build/'+name+'.json'));p=Path('studio/Remaster')/(name+'.blend')
        assert p.is_file() and digest(p)==z['sha256'],name
        current[name]=z['sha256']
        for k in ('raster_nodes','images','videos','audio','strips','projectors','missing','external'):assert not z['reopen'][k],(name,k)
    for fn in sorted(source.glob('*/Print.json')):
        d=json.load(open(fn));p=source/d['output'];first=d['first'];last=d['last']
        if d['scene_sha256']!=current[d['take']]:
            old.append(d['name']);continue
        assert p.is_file() and p.stat().st_size==d['bytes'] and digest(p)==d['sha256'],p
        entries=[json.loads(t) for t in (fn.parent/'Frames.jsonl').read_text().splitlines()]
        assert [r['frame'] for r in entries]==list(range(first,last+1))
        for r in entries:
            i=r['frame']
            assert r['engine']=='CYCLES' and r['device']=='OPTIX' and r['resolution'][0]==3840 and r['resolution'][1] in (1600,1604,1608,2160)
            assert r['scene_sha256']==current[STAGE[i]]==d['scene_sha256'] and r['source']==STAGE[i]+'.blend'
            assert i not in rows,('duplicate',i,d['name'],rows.get(i,{}).get('print'))
            rows[i]=dict(r,print=d['name'])
        clips.append(d)
    holes=[]
    for f in range(1,3454):
        if f not in rows:
            if holes and holes[-1][1]==f-1:holes[-1][1]=f
            else:holes.append([f,f])
    clips.sort(key=lambda x:x['first']);print('CHECKED',len(clips),'PRINTS',len(rows),'FRAMES. MISSING',holes,'OBSOLETE',old,flush=True)
    if not allow_gaps:assert len(rows)==3453 and not holes,holes
    return clips,rows
def sat(v,s):
    y=(v*np.array([.2126,.7152,.0722],dtype=np.float32)).sum(-1,keepdims=True)
    return np.clip(y+s*(v-y),0.,1.)
def samples(pix):
    # 1D percentiles per channel only; no images in the transfer function.
    return np.percentile(pix,[1.,4.,9.,16.,24.,36.,50.,64.,76.,86.,93.,97.,99.5],axis=0)
def fit(target,lit):
    def color(t):return float(np.mean(np.max(t,axis=1)-np.min(t,axis=1)))
    saturation=float(np.clip(.69+.31*(color(target)+.014)/(color(lit)+.014),.806,1.036))
    inp=sat(lit,saturation)
    def transform(curves):
        return np.stack([np.interp(inp[:,j],X,c) for j,c in enumerate(curves)],axis=-1)
    a=samples(inp);b=samples(target)
    common=(b-a).mean(1);outputs=[]
    W=np.array([.48,.72,.89,1.,1.,1.,1.,1.,1.,.94,.92,.667,.448])
    for i in range(3):
        x=a[:,i];diff=(b-a)[:,i]
        delta=np.clip(.45*common+.33*diff,-.076,.076)
        t=x+delta
        v=np.clip(x[:,None]-X[:-1],0.,np.diff(X))
        # Local contrast is bounded. Fixed slope at black is softened only slightly.
        n=len(X)-1;lam=.051
        mat=np.vstack([v*W[:,None],np.eye(n)*lam,np.diff(np.eye(n),axis=0)*.054,np.diff(X)[None,:]*.96])
        y=np.r_[t*W,np.ones(n)*lam,np.zeros(n-1),1.*.96]
        sl=lsq_linear(mat,y,bounds=(.682,1.371)).x
        yy=np.r_[0.,np.cumsum(sl*np.diff(X))]
        yy=yy/max(1.,yy[-1]);outputs.append(yy)
    outputs=np.array(outputs)
    after=transform(outputs)
    # Do not push average absolute colour away from the measured material even if histograms are closer.
    def delta(v):return float(np.abs(v-target).mean()*255.)
    before=delta(lit);final=delta(after)
    if final>before+.34:
        saturation=1+(saturation-1)*.31;outputs=X+(outputs-X)*.28
        inp=sat(lit,saturation);after=transform(outputs);final=delta(after)
    if final>before+.21:saturation=1.;outputs=np.array([X]*3);final=before
    return dict(x=X.tolist(),rgb=np.round(outputs,6).tolist(),saturation=round(saturation,5),
            proof_rgb_mae_255=[round(before,4),round(final,4)],observations=len(inp))
def get_curve(i,seq,src,view):
    frames=seq[::max(1,len(seq)//21)][:24]
    original=src[np.array(frames)-1,2::5,2::5,::-1].reshape(-1,3).astype('f')/255.
    future=view[np.array(frames)-1,2::5,2::5,::-1].reshape(-1,3).astype('f')/255.
    return fit(original,future)
def decode(clip,buf):
    count=0
    for i,pix in enumerate(movie(Path('delivery/Native')/clip['output'])):
        f=clip['first']+i;assert f<=clip['last']
        buf[f-1]=pix;count+=1
    assert count==clip['count']
def run(a):
    t=time.time();clips,rows=verify(a.partial);folder=QA/a.label;folder.mkdir(exist_ok=True,parents=True)
    src=index('Original');viewfile=WORK/(a.label+'.npy')
    v=np.lib.format.open_memmap(viewfile,mode='w+',shape=(3577,200,480,3),dtype=np.uint8)
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for j,_ in enumerate(ex.map(lambda c:decode(c,v),clips)):
            if j%8==0:print('METERED',j+1,len(clips),round(time.time()-t,1),flush=True)
    v.flush()
    active=defaultdict(list)
    for z in sorted(rows):active[SHOT[z]].append(z)
    tunes={}
    for i,frames in active.items():tunes[str(i)]=get_curve(i,frames,src,v)
    angles=[v['proof_rgb_mae_255'] for v in tunes.values()]
    print('TRIMS',len(tunes),'MEAN TEST MAE',np.mean(angles,axis=0).round(3),flush=True)
    report={'method':'Bounded RGB curves and saturation only. One neutral-preserving transfer per shot; no masks or reference images in the edit.','shots':tunes}
    (folder/'Trim.json').write_text(json.dumps(report,indent=1))
    timeline=dict(active_frames=len(rows),black=124,clips=clips)
    (folder/'Prints.json').write_text(json.dumps(timeline,indent=1))
    (folder/'Ledger.jsonl').write_text(''.join(json.dumps(rows[f],ensure_ascii=False)+'\n' for f in sorted(rows)))
    print('TIMED',len(rows),round(time.time()-t,2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--label',default='Negative')
    p.add_argument('--partial',action='store_true');p.add_argument('--jobs',type=int,default=3)
    run(p.parse_args())
