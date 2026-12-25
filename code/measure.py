"""Offline measurement station. No Blender scene imports this module or receives any reference images.
Turn the supplied and old prints into time-indexed review proxies; use the same color conversion for all versions.
Only the numeric *lighting* solve and the independent keypoint file travel to the build.
"""
import os,sys,json,hashlib,shutil,subprocess,csv,time
from pathlib import Path
from fractions import Fraction
import cv2 as cv,numpy as np,imageio_ffmpeg as iio
cv.setNumThreads(1)
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
WORK=Path('work/measure');WORK.mkdir(parents=True,exist_ok=True)
QA=Path('critique');QA.mkdir(exist_ok=True)
CUTS=json.loads(Path('analysis/shots.json').read_text())[:69]
FIRST={e['start'] for e in CUTS}
FF=iio.get_ffmpeg_exe()
L=3453;N=3577;W=480;H=200
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as u:
        for b in iter(lambda:u.read(1<<22),b''):h.update(b)
    return h.hexdigest()
def receive(key):
    dst=WORK/(key+'.mp4');n,expect={'Original':(5,563085230),'Before':(6,642392807)}[key]
    if not dst.is_file() or dst.stat().st_size!=expect:
        tmp=dst.with_suffix('.receiving')
        with tmp.open('wb') as w:
            for i in range(n):
                with Path('state/ref/%s_%s.part'%(key,i)).open('rb') as u:shutil.copyfileobj(u,w,1024**2)
        assert tmp.stat().st_size==expect,(key,tmp.stat().st_size)
        tmp.replace(dst)
    if key=='Before':assert digest(dst)=='66411831ef4b8111213d15a57cf2ae9b7d84c8dc8d07c51595960263d1eaa231'
    return dst
def movie(src,w=W,h=H,full=False):
    filt=('' if full else 'crop=3840:1600:0:280,')+'scale=%s:%s:flags=area:in_color_matrix=bt709:out_range=full'%(w,h)
    cmd=[FF,'-nostdin','-loglevel','error','-threads','8','-i',str(src),'-map','0:v:0','-an','-sn','-filter_threads','3','-vf',filt,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,bufsize=3*w*h*2) as p:
        while True:
            b=p.stdout.read(w*h*3)
            if not b:break
            assert len(b)==w*h*3
            yield np.frombuffer(b,np.uint8).reshape(h,w,3)
        assert p.wait()==0
def saveview(name,src):
    dst=WORK/(name+'.npy');tmp=dst.with_suffix('.processing.npy')
    if dst.exists() and dst.stat().st_mtime>=src.stat().st_mtime:return
    arr=np.lib.format.open_memmap(tmp,mode='w+',dtype='uint8',shape=(N,H,W,3))
    start=time.time()
    for i,frame in enumerate(movie(src)):
        arr[i]=frame
        if i%700==0:print(name,i,round(time.time()-start,1),flush=True)
    arr.flush();del arr;assert i+1==N,i
    tmp.replace(dst)
def index(name):return np.load(WORK/(name+'.npy'),mmap_mode='r')
def makeboards(name):
    src=index('Original');candidate=index(name);path=QA/('First_review' if name=='Before' else 'Review')
    path.mkdir(exist_ok=True)
    for page in range(0,69,6):
        current=CUTS[page:page+6]
        board=np.full((len(current)*223+36,984,3),(18,16,16),np.uint8)
        for x,s in [(9,'REFERENCE     /     UPLOADED 4K'),(495,'CYCLES     /     '+name.upper())]:
            cv.putText(board,s,(x,20),cv.FONT_HERSHEY_DUPLEX,.45,(215,219,222),1,cv.LINE_AA)
        for k,c in enumerate(current):
            n=c['hero'];y=k*223+30
            board[y:y+H,8:8+W]=src[n-1];board[y:y+H,496:496+W]=candidate[n-1]
            cv.putText(board,'%02d    /    F%04d    /    %s'%(c['id'],n,c['title'].encode('ascii','ignore').decode()),(9,y+216),cv.FONT_HERSHEY_DUPLEX,.407,(129,187,232),1,cv.LINE_AA)
        cv.imwrite(str(path/('Board_%02d.jpg'%(page//6+1))),board,[1,94])
def positive(x):return np.maximum(x,0.)
def masks(pic):
    b,g,r=cv.split(pic.astype('f')/255)
    return [positive(np.minimum(r-g*1.18,r-b*1.08)-.027)*positive(np.minimum(.6,r-.07)),positive(np.minimum(g-r*1.012,g-b*1.065)-.014)*positive(np.minimum(.49,g-.045))]
def compare(name):
    a=index('Original');b=index(name)
    metric=['frame','shot','luma_MAE','structural_similarity','mean_luma_ref','mean_luma_render','temporal_error','ref_motion','render_motion','red_x_error','red_y_error','green_x_error','green_y_error','render_peak']
    shots={};items=[];start=time.time();prev=None
    for cut in CUTS:
        ix=cut['id'];rows=[];prev=None
        for n in range(cut['start'],cut['end']+1):
            x,y=[cv.cvtColor(z[n-1],cv.COLOR_BGR2GRAY).astype('f') for z in [a,b]]
            sx,sy=[cv.resize(k,(240,100),interpolation=cv.INTER_AREA) for k in [x,y]]
            def low(t):return cv.GaussianBlur(t,(9,9),1.5)
            u,v=low(sx),low(sy);u2=u*u;v2=v*v
            ssim=np.mean(((2*u*v+6.5025)*(2*(low(sx*sy)-u*v)+58.5225))/((u2+v2+6.5025)*(low(sx*sx)+low(sy*sy)-u2-v2+58.5225)))
            m=[0.,0.,0.]
            if prev is not None:
                px,py=prev;dx,dy=sx-px,sy-py
                m=[np.abs(dx-dy).mean(),np.abs(dx).mean(),np.abs(dy).mean()]
            prev=(sx,sy)
            def moments(t):
                z=cv.moments(t);return np.array([z['m10'],z['m01']])/z['m00'] if z['m00']>19 else np.array([np.nan,np.nan])
            xy=np.concatenate([moments(q)-moments(p) for p,q in zip(masks(a[n-1]),masks(b[n-1]))])
            row=[n,ix,*(round(float(k),5) for k in [np.abs(x-y).mean(),ssim,x.mean(),y.mean(),*m,*xy,y.max()])]
            items.append(row);rows.append(row)
        vals=np.array(rows)
        shots[ix]=dict(start=cut['start'],end=cut['end'],label=cut['title'],hero=cut['hero'],mae=round(float(vals[:,2].mean()),3),ssim=round(float(vals[:,3].mean()),5),
            mean_y=[round(float(k),3) for k in vals[:,4:6].mean(axis=0)],temporal=round(float(vals[1:,6].mean()),3),movement=[round(float(k),3) for k in vals[1:,7:9].mean(axis=0)])
    f=QA/(name+'_frames.csv')
    with f.open('w') as p:
        w=csv.writer(p);w.writerow(metric);w.writerows(items)
    f=QA/(name+'_shots.json');f.write_text(json.dumps(shots,indent=2))
    vals=np.array(items);assert len(vals)==3453
    out={'name':name,'frame_count':len(items),'tests':{'resolution':[480,200],'ssim_resolution':[240,100],'aperture':'3840 x 1600; 280 top/bottom removed','color':'BT.709 limited input; display RGB to OpenCV greyscale','temporal':'absolute difference of signed luma changes excluding cuts at 240x100, not a pose score','notes':'No spatial registration, no time shift, no brightness normalization. Smaller MAE and temporal error are better. Larger SSIM is better. None is a perceptual verdict.'},'mae':float(vals[:,2].mean()),'ssim':float(vals[:,3].mean()),'temporal':float(vals[[int(n) not in FIRST for n in vals[:,0]],6].mean()),'near_black':[int(t[0]) for t in vals if t[-1]<11],'zero_change':[int(t[0]) for t in vals if t[0] not in FIRST and t[8]<.0004],'tail_peak':int(np.max(b[L:]))}
    (QA/(name+'_overall.json')).write_text(json.dumps(out,indent=2))
    print('APERTURE',name,out['mae'],out['ssim'],out['temporal'],out['near_black'][:10],flush=True)
def prestage():
    for name in ('Original','Before'):
        src=receive(name);saveview(name,src)
    makeboards('Before');compare('Before')
    print('MEASUREMENTS READY',flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:prestage()
    else:
        name='Revised';src=Path(sys.argv[1])
        saveview(name,src);makeboards(name);compare(name)
