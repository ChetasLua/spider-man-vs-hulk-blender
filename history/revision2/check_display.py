"""Check the real Blender preview of the photometric timing against the
untimed plate and original reference at the active gate. Read only, no edit."""
from measure import *
from printer_lights import apply
from collections import Counter
def read_gate(pt):
    a=cv.imread(str(pt))
    assert a.shape==(2160,3840,3)
    return cv.resize(a[280:1880],(480,200),interpolation=cv.INTER_AREA)
def check(name):
    folder=QA/name
    q=folder/'LensTests'
    shots=json.load(open(folder/'Trim.json'))['shots']
    mask={j:v['id'] for v in CUTS for j in range(v['start'],v['end']+1)}
    table=[];raw=index(name);ref=index('Original')
    def stat(a,b):
        a,b=(cv.cvtColor(z,cv.COLOR_BGR2GRAY) for z in (a,b))
        return round(float(cv.mean(cv.absdiff(a,b))[0]),3)
    sheet=folder/'TimingDesk';sheet.mkdir(exist_ok=True)
    files=sorted(q.glob('????.png'))
    for i,p in enumerate(files):
        f=int(p.stem);j=mask[f];a=ref[f-1];b=raw[f-1];c=read_gate(p)
        x=shots[str(j)];samples=b[...,::-1].reshape(-1,3).astype('f')/255
        expected=np.uint8(apply(samples,np.array(x['rgb']),x['saturation']).reshape(200,480,3)[:,:,::-1]*255+.5)
        delta=stat(c,expected)
        pre=stat(a,b);post=stat(a,c)
        avg=[round(float(cv.cvtColor(z,cv.COLOR_BGR2GRAY).mean()),3) for z in [a,b,c,expected]]
        table.append(dict(shot=j,frame=f,pre_luma=pre,post_luma=post,approx_difference=delta,mean_luma=avg))
        if post>pre+.6 or delta>5:print('CHECK',j,f,pre,post,delta,avg)
        k=i%5
        if k==0:
            canvas=np.full((40+min(len(files)-i,5)*226,1464,3),(27,23,20),np.uint8)
            for h,title in enumerate(('REFERENCE','NATIVE   /   UNGRADED','BLENDER 4K   /   PROOF')):
                cv.putText(canvas,title,(8+h*486,23),cv.FONT_HERSHEY_DUPLEX,.50,(179,212,238),1,cv.LINE_AA)
        y=34+k*226
        for h,im in enumerate([a,b,c]):
            xx=8+h*486;canvas[y:y+200,xx:xx+480]=im
        cv.putText(canvas,'S%02d     F%04d      |      luma MAE     %.2f   >   %.2f     /     %s'%(j,f,pre,post,x.get('selection','base')),(9,y+217),cv.FONT_HERSHEY_DUPLEX,.425,(169,189,201),1,cv.LINE_AA)
        if k==4 or i==len(files)-1:cv.imwrite(str(sheet/('Look_%02d.jpg'%(i//5+1))),canvas,[1,96])
    v=np.mean([[it[k] for k in ['pre_luma','post_luma','approx_difference']] for it in table],axis=0)
    print('PROOFED',len(table),np.round(v,4))
    (sheet/'Tests.json').write_text(json.dumps(table,indent=1))
if __name__=='__main__':check(sys.argv[1])
