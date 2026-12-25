"""Final supervising printer notes: whole shots only, display-referred, no masks.
Never changes the cameras, mesh deformation, times, or visibility.
The ten x positions are the fixed X table in timing.py. Blend percentages below
refer to amounts of the analytical first grade, not to any image or plate.
"""
from printer_lights import QA,WORK,index,apply,X,DIRECTIONS,NEUTRAL,direction,stats,summarize,LU
from pathlib import Path
import sys,json,numpy as np,os
# saturation; curve luminance ordinates, restrained cool/warm mids, analytical blend fraction
TRIMS={
6:(.86,[0,.042,.101,.187,.303,.437,.585,.753,.904,1],(-.012,0,.014),.24),
12:(.96,[0,.045,.102,.178,.271,.389,.542,.722,.874,1],(.002,-.004,.008),.12),
14:(.94,[0,.035,.086,.175,.326,.50,.688,.815,.937,1],(0.,.001,.004),.14),
22:(.89,[0,.034,.083,.16,.283,.430,.598,.778,.917,1],(-.013,0.,.012),.19),
23:(.94,[0,.041,.105,.202,.327,.451,.604,.772,.913,1],(-.005,.003,.006),.09),
24:(.814,[0,.039,.094,.176,.288,.432,.590,.769,.901,1],(-.009,.005,.017),.17),
35:(.84,[0,.041,.109,.215,.353,.486,.651,.815,.933,1],(-.005,.002,.008),.24),
39:(.9,[0,.032,.071,.141,.253,.410,.586,.760,.901,1],(.009,-.005,-.008),.18),
62:(.73,[0,.031,.063,.112,.194,.338,.610,.831,.935,1],(-.007,.002,.012),.085),
63:(.675,[0,.027,.049,.085,.141,.249,.439,.688,.867,1],(-.010,.000,.021),.03),
65:(.632,[0,.026,.043,.072,.120,.210,.375,.647,.847,1],(-.010,.002,.023),.025),
67:(.88,[0,.036,.096,.182,.302,.444,.606,.779,.919,1],(0.,0.,.005),.14)}
# Retain motivated light when a cyan discharge is part of the action.
ADVICE={42:.48,43:.40,44:.36,45:.32,46:.49,47:.43,48:.37,53:.53,54:.41}
def tune(i,c,w):
    if i in ADVICE:
        a,b=direction(i);f=ADVICE[i]
        return (1-f)*c+f*a,(1-f)*w+f*b
    v,levels,cast,base=TRIMS[i]
    fade=(np.sin(X*np.pi)**.75)[None,:]
    ans=np.array(levels)[None,:]+np.array(cast)[:,None]*fade
    return (1-base)*ans+base*c,(1-base)*v+base*w
def run(key):
    r=QA/key;orig=r/'Analytic.json'
    if not orig.exists():orig.write_bytes((r/'Trim.json').read_bytes())
    a=json.loads(orig.read_text());shots=a['shots']
    neg=index(key);ref=index('Original')
    blocks=json.load(open('analysis/shots.json'))[:69]
    available={f for item in json.load(open(r/'Prints.json'))['clips'] for f in range(item['first'],item['last']+1)}
    report={}
    for i in sorted(set(TRIMS)|set(ADVICE)):
        k=str(i)
        if k not in shots:continue
        d=shots[k];before=np.array(d['rgb']);v=d['saturation']
        assert np.allclose(d['x'],X)
        c,w=tune(i,before,v)
        slope=np.diff(c,axis=1)/np.diff(X)
        assert float(slope.min())>.24 and float(slope.max())<1.96 and np.allclose(c[:,0],0.) and c.max()<=1.00001
        s=blocks[i-1];frames=np.array([f for f in range(s['start'],s['end']+1) if f in available])
        points=frames-1
        b=neg[points,3::8,4::8,::-1].astype('f').reshape(-1,3)/255.
        y=ref[points,3::8,4::8,::-1].astype('f').reshape(-1,3)/255.
        def errors(n):
            diff=n-y
            return np.array([np.abs(diff@LU).mean(),np.abs(diff).mean(),np.abs(diff.mean(0)).mean(),np.mean(np.abs(stats(n)[0]-ty))])*255.
        ty=stats(y)[0]
        h=errors(b);p=errors(apply(b,before,v))
        trials=[]
        for f in ([1.,.8,.5,.25,0.] if i not in (63,65) else [1.,.84,.65,.36,0.]):
            c1=c*f+before*(1.-f);w1=w*f+v*(1.-f)
            e=errors(apply(b,c1,w1));loss=e@np.array([.42,.31,.10,.17])
            # A tiny preference for the reviewed artistic setting; solid regression gates.
            loss=loss-(.43 if i in TRIMS else .21)*f
            if f and (e[0]>max(h[0],p[0])+1.28 or e[1]>max(h[1],p[1])+1.70):loss+=5.
            trials.append((float(loss),c1,w1,e,f))
        _,cc,ww,mix,dose=min(trials,key=lambda row:row[0])
        # Resolve contradictory mid-shot exposure changes by favoring a gentler,
        # manually reviewed shoulder over the globally nearest quantile match.
        recommended={6:.25,12:.80,14:.5,22:.5,23:.8,24:.8,39:.5,62:.0,67:.25,53:.5}
        if i in recommended:
            _,cc2,ww2,mix2,dose2=next(t for t in trials if t[-1]==recommended[i])
            if mix2[0]<=max(h[0],p[0])+1.9 and mix2[1]<=max(h[1],p[1])+2.20:cc,ww,mix,dose=cc2,ww2,mix2,dose2
        report[k]={'frames':len(points),'strength':dose,'raw':h.round(3).tolist(),'analytical':p.round(3).tolist(),'released':mix.round(3).tolist(),
            'mean_rgb_y_target':summarize(y)['mean'],'mean_rgb_y_released':summarize(apply(b,cc,ww))['mean']}
        if dose:
            d.update(rgb=cc.round(6).tolist(),saturation=round(float(ww),5),selection=d['selection']+' + supervised',
                     proof_rgb_mae_255=[round(float(h[1]),4),round(float(mix[1]),4)],observations=int(len(y)))
        print('PRINT',i,dose,round(float(ww),3),*[round(float(z[0]),2) for z in [h,p,mix]],flush=True)
    (r/'Supervision.json').write_text(json.dumps(dict(method='One global monotone transfer for each complete shot. Metrics on every eighth pixel (x and y) over all included frames; [Y MAE, RGB MAE, mean color offset, quantile residual] before the final Blender encode.',shots=report),indent=1))
    (r/'Trim.json').write_text(json.dumps(a,indent=1))
    print('SUPERVISED',len(report),len(shots),flush=True)
if __name__=='__main__':run(sys.argv[1])
