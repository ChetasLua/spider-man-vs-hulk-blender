"""Dailies: conservative shot-level color timing under a fixed visual brief.
Only 30 curve points and one saturation number per camera leave the bench.
Every frame of a shot gets exactly the same removable grade. Comparisons use
display RGB statistics on cropped 480x200 proxy data; no raster material is exported.
"""
from timing import QA,WORK,ROOT,index,X,sat,lsq_linear,json,np,time,cv
from collections import defaultdict
import os,sys
from pathlib import Path
DIRECTIONS={ # R, G, B, saturation, contrast about 40% display; notes from the colorist
42:(1.05,1.035,1.05,.89,.99),43:(1.,1.,1.015,.95,.955),
44:(.975,1.005,1.025,1.07,.97),45:(1.,1.,1.,.91,1.02),
46:(.995,1.015,1.02,.88,1.065),47:(1.,1.03,1.015,.93,1.015),
48:(.92,.945,.96,1.,1.07),53:(1.015,.96,.965,.80,1.025),54:(.945,.965,.975,.91,1.08)}
LU=np.array([.299,.587,.114],dtype='f')
NEUTRAL=np.array([X]*3)
def stats(inp):
    a=np.column_stack((inp,inp@LU))
    b=np.percentile(a,[2.,7.,16.,27.,39.,50.,63.,74.,86.,94.,98.7],axis=0)
    return b,np.mean(a,0),np.mean(np.ptp(inp,axis=1))
def summarize(inp):
    b,m,c=stats(inp)
    return dict(mean=np.round(m*255,2).tolist(),spread=round(float((b[-2,-1]-b[1,-1])*255),2),chroma=round(float(c*255),2))
def apply(v,c,w):
    v=sat(v,w)
    return np.stack([np.interp(v[:,i],X,c[i]) for i in range(3)],axis=-1).astype('f')
def clamp_curve(a):
    # Prevent muddy black or hard clipping. Neutral cross-channel highlights.
    C=np.clip(np.diff(a,axis=1)/np.diff(X),.676,1.392)
    w=C@np.diff(X)
    for j in range(3):
        if w[j]>1.:C[j]=C[j]-(C[j]-.676)*((w[j]-1.)/(w[j]-.676))
        if w[j]<.972:C[j]=C[j]+(1.392-C[j])*((.972-w[j])/(1.392-w[j]))
    out=np.column_stack((np.zeros(3),np.cumsum(C*np.diff(X),axis=1)))
    return np.clip(out,0.,1.)
def direction(idx):
    r,g,b,satw,k=DIRECTIONS[idx]
    # Roll off at both ends instead of tinting pure blacks or highlights.
    center=X+.0
    fade=np.minimum(1,np.minimum(X/.105,(1.-X)/.235))
    h=np.array([r,g,b]).reshape(3,1)
    n=X+fade*(((center-.40)*k+.40)*h-center)
    return clamp_curve(n),satw
def proof(idx,row,src,neg,fr):
    def samples(arr,fs,step=7):
        return arr[np.array(fs)-1,3::step,2::step,::-1].reshape(-1,3).astype('f')/255.
    scan=fr[::max(1,len(fr)//22)][:25];train=scan[::2];held=scan[1::2] or scan
    ref=samples(src,train);img=samples(neg,train)
    truth,avg,saturation=stats(ref)
    old,prev,cs=stats(img)
    v0=samples(neg,held);v1=samples(src,held)
    val=stats(v1)
    def estimate(c,w):
        q=apply(v0,c,w);s,m,u=stats(q)
        e=np.abs(q-v1)
        l=float(np.mean(np.abs((q-v1)@LU))*255.)
        rgb=float(np.mean(e)*255.)
        dist=float((.49*np.mean(abs(s-val[0]))+.30*np.mean(abs(m-val[1]))+
               .09*abs(u-val[2])+.12*abs(s[-2,-1]-s[1,-1]-(val[0][-2,-1]-val[0][1,-1])))*255)
        penalty=.40*abs(w-1.)+4.*np.mean(np.abs(c-NEUTRAL))
        return np.array([.37*l+.37*rgb+.26*dist+penalty,l,rgb,dist])
    mono=clamp_curve(np.array(row['rgb']));sw=float(row['saturation'])
    # Adjust residual exposure and cast at low and middle densities only.
    chroma=np.clip(.61+.39*(saturation+.018)/(cs+.018),.815,1.055)
    satw=float(.34*sw+.66*chroma)
    film=sat(img,satw)
    sm,mi,cc=stats(film)
    # Eleven quantiles by channel. Robust derivative constraints protect silhouette edges.
    gain=np.clip(truth-sm,-.103,.103)
    delta=(.55*gain[:,:3]+.45*gain[:,3:4])
    curves=[]
    for j in range(3):
        delta_j=delta[:,j]
        xx=sm[:,j];zz=xx+.93*delta_j
        A=np.clip(xx[:,None]-X[:-1],0.,np.diff(X));n=len(X)-1
        weight=np.array([.33,.61,.8,1,1,1,1,1,.89,.63,.38])
        mat=np.vstack([A*weight[:,None],np.eye(n)*.047,np.diff(np.eye(n),axis=0)*.055,np.diff(X)[None,:]*1.25])
        res=np.r_[weight*zz,np.ones(n)*.047,np.zeros(n-1),1.25]
        r=lsq_linear(mat,res,bounds=(.715,1.365)).x
        curves.append(np.r_[0.,np.cumsum(r*np.diff(X))])
    rich=clamp_curve(np.asarray(curves))
    candidates=[('untimed',NEUTRAL,1.),('basic',mono,sw),('fine',rich,satw),
                ('soft',mono*.70+NEUTRAL*.30,.7*sw+.30)]
    if idx in DIRECTIONS:
        guided,gs=direction(idx)
        for key,u,num in [('colorist',guided,gs),('split',.54*mono+.46*guided,.54*sw+.46*gs),
                            ('print',.56*rich+.44*guided,.56*satw+.44*gs)]:
            candidates.append((key,u,num))
    ranked=[(lab,c,w,estimate(c,w)) for lab,c,w in candidates]
    ident=ranked[0][3];base=ranked[1][3]
    def score(v):
        lab,c,w,e=v
        if e[1]>ident[1]+.27 or e[2]>ident[2]+.20:return float('inf')
        if e[1]>base[1]+.46 or e[2]>base[2]+.41:return float('inf') if lab!='untimed' else e[0]+.06
        return float(e[0])-(.17 if lab in ('print','split') else .06 if lab in ('colorist','basic') else 0.)
    title,c,w,e=min(ranked,key=score)
    picked={'x':X.tolist(),'rgb':c.round(6).tolist(),'saturation':round(float(w),5),
            'proof_rgb_mae_255':np.round([ident[2],e[2]],4).tolist(),'observations':int(len(v0)),'selection':title}
    detail={'choice':title,'sampled':scan,'held':held,'selected':e.round(4).tolist(),
            'candidates':{t:g.round(4).tolist() for t,_,_,g in ranked},'reference':summarize(v1),
            'before':summarize(v0),'after':summarize(apply(v0,c,w))}
    return picked,detail
def run(key):
    root=QA/key
    init=root/'Basic.json'
    if not init.exists():init.write_bytes((root/'Trim.json').read_bytes())
    inp=json.loads(init.read_text())
    src=index('Original');neg=index(key)
    shots=json.load(open('analysis/shots.json'))[:69];time0=time.time()
    held=set(g['frame'] for g in (json.loads(x) for x in (root/'Ledger.jsonl').read_text().splitlines()))
    out={};notes={};counts=defaultdict(int)
    for d in shots:
        i=d['id'];j=str(i)
        if j not in inp['shots']:continue
        f=[n for n in range(d['start'],d['end']+1) if n in held];assert f
        out[j],notes[j]=proof(i,inp['shots'][j],src,neg,f)
        counts[out[j]['selection']]+=1
        if i in DIRECTIONS:print('MATCH',i,out[j]['selection'],out[j]['saturation'],notes[j]['reference']['mean'][-1],notes[j]['before']['mean'][-1],notes[j]['after']['mean'][-1],flush=True)
    assert len(out)==len(inp['shots'])
    for n in ['untimed','basic','selected']:
        print(n,np.mean([g['selected'] if n=='selected' else g['candidates'][n] for g in notes.values()],axis=0).round(3))
    report=dict(method='One bounded, monotone RGB transfer and constant saturation per shot. No masks, spatial transforms, or image inputs to the grade.',shots=out)
    (root/'Trim.json').write_text(json.dumps(report,indent=1))
    (root/'PrinterNotes.json').write_text(json.dumps(dict(measurement='Approximate display-referred curve trials on held proxy samples. Rows: combined cost, luma MAE, RGB MAE, distribution residual. See Revised_overall.json for the decoded print result.',shots=notes),indent=1))
    print('DENSITIES',len(out),round(time.time()-time0,2),dict(counts),flush=True)
if __name__=='__main__':run(sys.argv[1])
