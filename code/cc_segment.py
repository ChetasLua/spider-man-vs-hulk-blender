"""cc_segment.py TAKE.. [--shots 1 2] [--out work/cc/seg]: one pass over the finished negatives of a take.
Reads each PNG once, times the shot (30 curve points + saturation), matches lens softness and grain amplitude
to numbers measured from the reference, and writes one H.264 segment per shot. No reference pixel enters the picture."""
import sys,json,hashlib,subprocess,time,argparse,math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from measure import index,cv,np,CUTS
from timing import get_curve
from printer_lights import proof
import torch,imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();D='cuda'
p=argparse.ArgumentParser();p.add_argument('takes',nargs='+');p.add_argument('--shots',type=int,nargs='*');p.add_argument('--out',default='work/cc/seg');p.add_argument('--cq',type=int,default=16);p.add_argument('--stages',default='studio/Stages')
a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
CASES=json.load(open('code/cases.json'));SRC=index('Original');cv.setNumThreads(2)
def refl(n):
    b=subprocess.run([FF,'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i','work/measure/Original.mp4','-an','-frames:v','1','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
    q=np.frombuffer(b,'u1').reshape(2160,3840);return torch.tensor(q[290:1870].copy(),device=D).float()
def spec(y):
    y=y-y.mean();w=torch.hann_window(y.shape[0],device=D)[:,None]*torch.hann_window(y.shape[1],device=D)[None]
    P=torch.fft.rfft2(y*w).abs()**2;fy=torch.fft.fftfreq(y.shape[0],device=D)[:,None];fx=torch.fft.rfftfreq(y.shape[1],device=D)[None]
    r=torch.sqrt(fy*fy+fx*fx);k=(r*80).long().clamp(max=39);s=torch.zeros(40,device=D,dtype=torch.double).index_add_(0,k.flatten(),P.double().flatten());c=torch.bincount(k.flatten(),minlength=40)
    return (s/c.clamp(min=1)/(w**2).sum().double()).cpu().numpy()
def blur(x,s):
    if s<.25:return x
    n=int(math.ceil(3*s));k=torch.exp(-(torch.arange(-n,n+1,device=D).float()**2)/(2*s*s));k=k/k.sum();c=x.shape[0]
    x=torch.nn.functional.pad(x[None],(n,n,n,n),mode='replicate')
    x=torch.nn.functional.conv2d(x,k.view(1,1,1,-1).expand(c,1,1,-1),groups=c);return torch.nn.functional.conv2d(x,k.view(1,1,-1,1).expand(c,1,-1,1),groups=c)[0]
def hue(v,k):
    # numpy display RGB -> soft membership of suit red (k=0) or olive skin (k=1)
    r,g,b=v[...,0],v[...,1],v[...,2]
    x=((r-np.maximum(g,b))/np.maximum(r,.02)-.30)/.32 if k==0 else (np.minimum((g-r)/np.maximum(g,.02)+.02,(g-b)/np.maximum(g,.02))-.03)/.16
    x=np.clip(x,0,1);return x*x*(3-2*x)*np.clip((v.max(-1)-.05)/.12,0,1)
def huet(v,k):
    r,g,b=v[0],v[1],v[2]
    x=((r-torch.maximum(g,b))/r.clamp(min=.02)-.30)/.32 if k==0 else (torch.minimum((g-r)/g.clamp(min=.02)+.02,(g-b)/g.clamp(min=.02))-.03)/.16
    x=x.clamp(0,1);return x*x*(3-2*x)*((v.max(0).values-.05)/.12).clamp(0,1)
DEF=[(.0,.035,-.02),(.0,.0,.0)]
LUM=torch.tensor([.2126,.7152,.0722],device=D).view(3,1,1)
for take in a.takes:
    c=CASES[take];t0=time.time();sha=hashlib.sha256((Path(a.stages)/(take+'.blend')).read_bytes()).hexdigest();have={};alt={}
    for led in sorted(Path('work/prints').glob(take+'_*/Frames.jsonl')):
        for l in led.read_text().splitlines():
            try:r=json.loads(l)
            except ValueError:continue
            if r['samples']<12 or 'Cost' in led.parent.name:continue
            if r['scene_sha256']==sha:have[r['frame']]=led.parent
            alt.setdefault((led.stat().st_mtime,led.parent),set()).add(r['frame'])
    for s in CUTS:
        lo,hi=max(s['start'],c['start']),min(s['end'],c['end']);rng=[n for n in range(lo,hi+1)] if lo<=hi else [];carried=False
        if rng and not all(n in have for n in rng):
            for (mt,d),fs in sorted(alt.items(),reverse=True,key=lambda x:x[0][0]):
                if all(n in fs for n in rng):
                    for n in rng:have[n]=d
                    carried=True;break
        fr=[n for n in rng if n in have]
        if not fr or (a.shots and s['id'] not in a.shots):continue
        if fr!=list(range(fr[0],fr[-1]+1)):print('HOLES',take,s['id']);continue
        name='S%02d_%04d_%04d'%(s['id'],fr[0],fr[-1]);t=time.time();raw={};proj=np.zeros((3577,200,480,3),'u1')
        def get(n):
            for _ in range(3):
                m=cv.imdecode(np.frombuffer((have[n]/('%04d.png'%n)).read_bytes(),'u1'),1)
                if m is not None:break
            h=m.shape[0];proj[n-1]=cv.resize(m[(h-1600)//2:(h+1600)//2],(480,200),interpolation=cv.INTER_AREA);z=max(0,(h-1604)//2);raw[n]=m[z:h-z]
        with ThreadPoolExecutor(4) as e:list(e.map(get,fr))
        io=time.time()-t;g,notes=proof(s['id'],get_curve(s['id'],fr,SRC,proj),SRC,proj,fr)
        X=np.array(g['x']);lut=torch.tensor(np.stack([np.interp(np.linspace(0,1,4097),X,q) for q in g['rgb']]),device=D).float();S=g['saturation']
        st=max(1,len(fr)//14);A=np.concatenate([SRC[n-1][::2,::2,::-1].reshape(-1,3) for n in fr[::st]])/255.;B=np.concatenate([proj[n-1][::2,::2,::-1].reshape(-1,3) for n in fr[::st]])/255.
        yy=(B*np.array([.2126,.7152,.0722])).sum(-1,keepdims=True);B=np.clip(yy+S*(B-yy),0,1);B=np.stack([np.interp(B[:,i],X,g['rgb'][i]) for i in range(3)],1);sec=[]
        for k in (0,1):
            wa,wb=hue(A,k),hue(B,k)
            if wa.mean()>.004 and wb.mean()>.004:
                ma=(A*wa[:,None]).sum(0)/wa.sum();mb=(B*wb[:,None]).sum(0)/wb.sum();main=0 if k==0 else 1
                d=(ma/ma[main]-mb/mb[main])*.85;gain=float(np.clip((ma[main]/mb[main]-1)*.35,-.12,.12));d=np.clip(d,-.10,.10);d[main]=0;sec.append([gain]+[float(d[i]) for i in range(3) if i!=main])
            else:sec.append(list(DEF[k]))
        wr=hue(A,0);bg=float(np.clip((A*wr[:,None]).sum(0)[2]/max((A*wr[:,None]).sum(0)[1],1e-6),.8,1.3)) if wr.mean()>.004 else 1.18
        g['secondary']=dict(red=sec[0],olive=sec[1],red_blue_over_green=round(bg,3))
        def grade(n):
            x=torch.tensor(raw[n],device=D).flip(2).permute(2,0,1).float()/255;x=(S*x+(1-S)*(x*LUM).sum(0,keepdim=True)).clamp(0,1)*4096
            i=x.floor().long().clamp(max=4095);f=x-i;L=torch.stack([lut[j][i[j]] for j in range(3)]);H=torch.stack([lut[j][i[j]+1] for j in range(3)]);v=(L+(H-L)*f).clamp(0,1)
            for k in (0,1):
                w=huet(v,k);q=sec[k];main=0 if k==0 else 1;o=[i for i in range(3) if i!=main];base=v[main];u=v.clone();u[main]=base*(1+w*q[0]);u[o[0]]=v[o[0]]+w*base*q[1];u[o[1]]=v[o[1]]+w*base*q[2];v=u.clamp(0,1)
                if k==0:v=torch.stack([v[0],v[1],v[2]-w*(v[2]-bg*v[1]).clamp(min=0)])
            return v
        q=sorted({fr[len(fr)*k//6] for k in (1,3,5)});R=0;N=0
        for n in q:
            y=(grade(n)*LUM).sum(0)*255;h=y.shape[0];z=(h-1580)//2;N=N+spec(y[z:z+1580]);R=R+spec(refl(n))
        f=(np.arange(40)+.5)/80;print('SPEC',s['id'],np.round(np.log10(R[::3]/len(q)+1e-9),1).tolist(),np.round(np.log10(N[::3]/len(q)+1e-9),1).tolist());b=slice(6,24);lr=np.log(R[b]/len(q)+.02);best=None
        for sg in np.arange(0,1.95,.05):
            d=np.log(N[b]/len(q)*np.exp(-4*np.pi**2*sg*sg*f[b]**2)+.02)-lr;cost=float(np.mean(np.where(d>0,d*d,1.6*d*d)));best=min(best or (9e9,0),(cost,float(sg)))
        sig=best[1]
        fl=float(np.median(R[30:36])/len(q));post=float(np.median(N[30:36]*np.exp(-4*math.pi**2*sig*sig*f[30:36]**2))/len(q));gr=float(np.clip(math.sqrt(max(0,fl-post)),0,1.1))
        o=out/(name+'.h264');enc=subprocess.Popen([FF,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','yuv420p','-s','3840x2160','-r','24000/1001','-i','-','-c:v','h264_nvenc','-preset','p6','-profile:v','high','-rc','constqp','-qp',str(a.cq),'-bf','0','-g','24','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',str(o)],stdin=subprocess.PIPE)
        G=torch.Generator(device=D);err=[]
        for n in fr:
            x=blur(grade(n),sig)*255;G.manual_seed(n);h=x.shape[1]
            if gr>.1:x=x+blur(torch.randn((1,h,3840),device=D,generator=G),.6)*gr*2.1
            Y=torch.zeros((3,2160,3840),device=D);z=(2160-h)//2;Y[:,z:z+h]=x.clamp(0,255);y=.2126*Y[0]+.7152*Y[1]+.0722*Y[2];dt=torch.rand((2160,3840),device=D,generator=G)
            dn=torch.nn.functional.avg_pool2d;yy=(16+y*219/255+dt).floor();u=dn(((Y[2]-y)/1.8556)[None],2)[0]*224/255+128.5;v=dn(((Y[0]-y)/1.5748)[None],2)[0]*224/255+128.5
            enc.stdin.write(torch.cat([yy.clamp(16,235).byte().flatten(),u.clamp(16,240).byte().flatten(),v.clamp(16,240).byte().flatten()]).cpu().numpy().tobytes())
        enc.stdin.close();rc=enc.wait();np.save(out/(name+'.npy'),proj[fr[0]-1:fr[-1]])
        json.dump(dict(take=take,shot=s['id'],first=fr[0],last=fr[-1],sha=sha,trim=g,sigma=round(sig,3),grain=round(gr,3),carried=carried,prints=sorted({str(have[n]) for n in fr}),bytes=o.stat().st_size,sha256=hashlib.sha256(o.read_bytes()).hexdigest()),open(out/(name+'.json'),'w'))
        print('SEG',name,take,len(fr),'read',round(io,1),'all',round(time.time()-t,1),'sigma',round(sig,2),'grain',round(gr,2),'sec',[[round(x,3) for x in q] for q in sec],'MB',round(o.stat().st_size/1e6,1),'rc',rc,flush=True)
print('SEGMENTS_DONE',flush=True)
