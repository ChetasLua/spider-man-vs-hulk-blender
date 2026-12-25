"""Review only. Compare native scene renders from the reopened master against
the independently encoded edition. Does not require any source-video frame.
"""
from measure import *
import math
def shade(frame):
    im=cv.imread(str(QA/'NativeWitness'/('%04d.png'%frame)),cv.IMREAD_COLOR)
    assert im is not None and im.shape==(2160,3840,3),(frame,None if im is None else im.shape)
    return cv.resize(im[280:1880],(480,200),interpolation=cv.INTER_AREA)
def fingerprint(im):
    w=cv.cvtColor(im,cv.COLOR_BGR2GRAY).astype(np.float32)
    return cv.resize(w,(96,40),interpolation=cv.INTER_AREA)
def folded():
    d=QA/'NativeWitness';audit=json.loads((QA/'Full_3D_audit.json').read_text())
    ranges=audit['conform']
    edit=index('Revised');results=[]
    src=sorted(d.glob('????.png'));assert src
    for i,file in enumerate(src):
        f=int(file.stem)
        a=shade(f);b=edit[f-1]
        x=fingerprint(a);y=fingerprint(b)
        m=float(cv.absdiff(a,b).mean())
        v=float(np.mean(np.abs(x-y)))
        cc=float(np.corrcoef(x.ravel(),y.ravel())[0,1]) if min(x.std(),y.std())>.05 else None
        low=max(0,f-6);high=min(f+5,3453)
        rank=sorted((round(float(np.abs(x-fingerprint(edit[k])).mean()),3),k+1) for k in range(low,high)) if f<=3453 else [(0.,f)]
        best,idx=rank[0]
        stage=next((p['stage'] for p in ranges if p['frame_in']<=f<=p['frame_out']),'Black')
        flag=m>14. or (cc is not None and cc<.91) or (abs(idx-f)>0 and v-best>3.0)
        results.append(dict(frame=f,stage=stage,render_sha256=digest(file),mae_rgb=round(m,3),mae_luma=round(v,3),
                 correlation=round(cc,5) if cc is not None else None,nearest_frame=idx,nearest_mae=best,review=bool(flag)))
        print('NATIVE MATCH',stage,f,round(m,2),round(cc or 0.,4),idx,bool(flag),flush=True)
        if i%5==0:
            buf=np.full((80+min(5,len(src)-i)*241,1008,3),(20,19,18),np.uint8)
            def title(t,x,y,size=.46):cv.putText(buf,t,(x,y),cv.FONT_HERSHEY_DUPLEX,size,(139,201,241),1,cv.LINE_AA)
            title('SPIDER-MAN  /  HULK        3D SCENE CHECK',16,26,.6)
            title('REOPENED BLENDER MASTER',16,55)
            title('4K VIEWING COPY',512,55)
        j=i%5;v=241*j+68
        buf[v:v+200,16:496]=a;buf[v:v+200,512:992]=b
        title('F %04d    /    %s     /    mean RGB difference  %.2f of 255'%(f,stage,m),16,v+221)
        if j==4 or i==len(src)-1:cv.imwrite(str(d/('Comparison_%02d.jpg'%(i//5+1))),buf,[1,97])
    (d/'Witness.json').write_text(json.dumps(dict(master_sha256=audit['sha256'],tests=results,
       method='Reopened linked scenes in Cycles vs decoded final MP4. RGB at 480 x 200; luma check at 96 x 40; no alignment. Native rerenders use different samples, bounces and view transform approximation, so small residuals are expected.'),indent=2))
if __name__=='__main__':folded()
