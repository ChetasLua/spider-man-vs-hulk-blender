"""Color and motion measurements for shot 66, separate from the blind 48-pair test."""
from measure import *
import random,secrets
def score(truth,mov):
    p=[];prev=None;rows=[]
    for k in range(len(mov)):
        x,y=[cv.cvtColor(z[k],cv.COLOR_BGR2GRAY).astype('f') for z in [truth,mov]]
        sx,sy=[cv.resize(i,(240,100),interpolation=cv.INTER_AREA) for i in [x,y]]
        low=lambda t:cv.GaussianBlur(t,(9,9),1.5)
        u,v=low(sx),low(sy);u2=u*u;v2=v*v
        ssim=np.mean(((2*u*v+6.5025)*(2*(low(sx*sy)-u*v)+58.5225))/((u2+v2+6.5025)*(low(sx*sx)+low(sy*sy)-u2-v2+58.5225)))
        if prev is not None:
            px,py=prev;dx,dy=sx-px,sy-py
            p.append(np.abs(dx-dy).mean())
        prev=(sx,sy)
        rows.append((np.abs(x-y).mean(),ssim))
    return dict(mae=float(np.mean(rows,axis=0)[0]),ssim=float(np.mean(rows,axis=0)[1]),temporal=float(np.mean(p)))
a=index('Original')[3131:3187];b=index('Revised')[3131:3187]
ins=Path('delivery/Shot_66_Performance_4K.mp4')
rep=json.load(open('critique/Alternates/Performance_4K.json'))
assert len(rep['frames'])==56 and digest(Path('critique/Alternates/Performance.blend'))==rep['sha256']
for k,fr in enumerate(rep['frames']):
    assert fr['frame']==3132+k and fr['sha256']==digest(Path('/tmp/Portrait66/%04d.png'%(3132+k)))
c=np.stack(list(movie(ins)))
assert c.shape==(56,200,480,3)
assert np.min(np.mean(np.abs(c[1:].astype('f')-c[:-1]),axis=(1,2,3)))>0
r={'main':score(a,b),'pickup':score(a,c),'samples':56,'range':[3132,3187],'movie_sha256':digest(ins)}
print('IMPACT',r,flush=True)
p=Path('critique/Alternates')
(p/'Metrics66.json').write_text(json.dumps(r,indent=1))
ff=[3132,3143,3152,3164,3176,3187]
z=np.full((1448,1476,3),(16,16,16),np.uint8)
def label(t,x,y):cv.putText(z,t,(x,y),cv.FONT_HERSHEY_DUPLEX,.49,(167,203,236),1,cv.LINE_AA)
for i,title in enumerate(('REFERENCE    /    4K','NATIVE    /    SCORED CUT','PICKUP    /    PERFORMANCE')):label(title,10+489*i,30)
for i,f in enumerate(ff):
    y=48+233*i
    for j,m in enumerate([a,b,c]):z[y:y+200,10+j*489:490+j*489]=m[f-3132]
    label('FRAME    '+str(f),10,y+221)
cv.imwrite(str(p/'After66.jpg'),z,[1,97])
out=Path('critique/Screening/Portrait');out.mkdir(exist_ok=True)
reveal=out/'Reveal.json'
if not reveal.exists():
    rng=random.Random(secrets.randbits(52));key=[]
    for k,f in enumerate([3134,3143,3151,3159,3165,3170,3175,3185]):
        if k%4==0:z=np.full((960,1476,3),(16,16,16),np.uint8)
        y=40+237*(k%4)
        order=[0,1,2];rng.shuffle(order)
        for j,q in enumerate(order):
            z[y:y+200,10+j*489:490+j*489]=[a,b,c][q][f-3132]
            label('%02d    /    %s'%(k+1,'ABC'[j]),10+489*j,y-13)
        key.append(dict(row=k+1,frame=f,source='ABC'[order.index(0)],main='ABC'[order.index(1)],pickup='ABC'[order.index(2)]))
        if k%4==3:cv.imwrite(str(out/('Card_%02d.jpg'%(1+k//4))),z,[1,97])
    reveal.write_text(json.dumps(key,indent=1))
print('PORTRAIT_CARDS',flush=True)
