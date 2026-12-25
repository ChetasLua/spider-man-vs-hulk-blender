"""Shield / picture-driven mix, 48 kHz / 24000:1001, first picture sample at zero.
Only edits the ten Sound recordings. No generator, score writing or source movie audio.
Registration is by observed transient, not by a library clip boundary. All offsets
are samples at 48k. Group/nudge/pan/speed changes can be edited in cues4.txt.
"""
import os,sys,json,math,hashlib,subprocess,csv
from pathlib import Path
from collections import Counter
from functools import lru_cache
from fractions import Fraction
import numpy as np,scipy.signal as sig,scipy.ndimage as ndi,soundfile as sf,pyloudnorm as pyln
import imageio_ffmpeg
from listen import prepare
root=Path(__file__).resolve().parents[1];os.chdir(root)
SR=48000;SPF=2002;N=3577*SPF;meter=pyln.Meter(SR)
Q=Path('audio');dest=Path('delivery');dest.mkdir(exist_ok=True)
sources=json.loads((Q/'Wind_map.json').read_text());banks={}
def read(k):
 p=sources[k]['path']
 assert Path(p).stat().st_size==sources[k]['bytes']
 x,sr=sf.read(p,dtype='float32',always_2d=True)
 assert sr==SR and x.shape[1]==2 and np.isfinite(x).all()
 return x
def field(bank,*items):
 for row in items:
  names,x,mark,z=row[:4]
  for name in names.split():
   assert name not in banks,name
   banks[name]=(bank,x,mark,z)
field('Force',('foot boot',0,.055,.96),('step heavy',1.82,2.02,2.9),('fist kick',3.85,4.02,4.89),('punch slap',5.8,5.98,6.66),('sack',7.71,7.95,9.16),('tackle thump',9.75,10.02,11.23),('slam hit',11.79,12.06,13.39),('crack',13.75,14.03,15))
field('Debris',('glass',.01,.19,2.61),('shard',.42,.76,2.22),('wall',3.02,3.18,5.56),('stones rubble',3.81,4.18,5.67),('scatter settle',4.66,5.04,6.35),('metal bell',6.46,6.66,8.92),('duct',6.77,7.31,8.8),('plaster dust',9.19,9.6,10.75),('grit dirt',9.88,10.16,11.39),('slab',11.73,11.99,15.3),('stone chips debris',12.18,12.43,13.83),('collapse',15.89,16.2,20.78),('roll',17.22,17.81,20.93))
field('Silk',('zip',0,.211,1.04),('web',1.47,1.673,2.72),('splat glue',2.97,3.235,4.17),('spool pull nylon',4.53,5.,6.28),('strain stretch',4.65,5.31,6.37),('silkbreak snapline',6.36,6.87,7.93),('whip brush skim',7.99,8.225,8.85),('air woosh future',9.54,10.03,10.87),('rise swift rush fly',11.09,11.44,12.87),('dive swoop',13.08,14.77,16.45))
field('Relay',('drop',0,.27,1.84),('spring',1,1.29,2.24),('snap lock',2.474,2.682,3.72),('ratchet servo',4.4,4.59,5.79),('chirp scan',6.32,6.52,7.55),('buzz sounder',7.76,8.04,9.23),('tick ticks',8.33,8.526,9.4),('click fit',9.48,9.68,10.37),('hinge creak',10.98,11.34,12.16),('rattle',12.25,12.45,13.08),('crush',13.,13.32,15.81),('grab',13.83,14.046,15.33))
field('Plasma',('zap sparks',0,.339,1.53),('coil',.46,.776,1.96),('charge',2.21,2.465,5.656),('core',3.,3.322,5.85),('current arcs',5.67,6.117,8.05),('bolt',6.265,6.46,7.65),('boom',8.25,8.442,11.93),('sputter',12.57,13.021,15.58),('thunder',15.77,15.946,19.85))
field('Beast',('nose inhale sniff',.02,1.034,2.22),('grunt',2.43,2.739,3.72),('bark',4.49,4.8,6.12),('growl',6.44,6.789,8.83),('roar',8.96,9.315,12.43),('snarl huff',12.6,13.326,15.79),('sigh',16.33,17.509,20.42),('exhale',17.31,17.66,20.26))
field('Cloth',('smack',.02,.236,.827),('skid skate ski',.03,.26,1.87),('shoe clothstep',2.13,2.263,3.75),('fabric cloth flex',4.25,4.541,5.88),('drag rip',6.02,6.68,7.85),('gasp',8.01,8.4,9.955),('effort cough',10.01,10.207,11.95),('breath',12.328,12.942,14.18),('breathe close pant',13.46,14.061,16.74),('strap hide cuff',5.982,6.33,7.16),('heartbeatcloth',14.289,14.746,15.55))
field('Wind',('wallair windup',.17,3.414,6.24),('flywheel',5.92,10.27,12.352),('springgun',12.45,12.722,14.43),('counter',15.952,16.128,17.54),('doublet',18.936,19.118,20.861),('hatch drum',21.977,22.198,23.966),('spray',24.951,25.373,28.459))
def db(v):return float(20*np.log10(max(float(v),1e-10)))
def amp(v):return 10.**(v/20.)
def edge(x,fi,fo):
 a=min(round(fi*SR),len(x)//2);b=min(round(fo*SR),len(x)//2)
 if a:x[:a]*=np.linspace(0,1,a,dtype='f')[:,None]**1.5
 if b:x[-b:]*=np.linspace(1,0,b,dtype='f')[:,None]**1.5
 return x
def filt(x,cut,band='highpass',order=2):
 return sig.sosfilt(sig.butter(order,cut,btype=band,fs=SR,output='sos'),x,axis=0).astype('f')
def peak(x):return float(np.max(np.abs(x)))
def truepk(x):
 m=0
 for n in range(0,len(x),SR*8):
  m=max(m,peak(sig.resample_poly(x[max(n-32,0):n+SR*8+32],4,1,axis=0)))
 return db(m)
def lc(x):return float(meter.integrated_loudness(x))
@lru_cache(None)
def raw(a):return read(a)
def transit(bank):
 return {'Force':22,'Debris':33,'Silk':62,'Relay':80,'Beast':39,'Cloth':95,'Plasma':32,'Wind':28}[bank]
def lay(bus,x,start):
 off=max(0,-start);p=max(0,start);n=min(N-p,len(x)-off)
 if n>0:bus[p:p+n]+=x[off:off+n]
# Space was recorded as an interior / street wind / broken room arc.
# Cross-cut different lengths and rates by location rather than looping a short noise.
fx=np.zeros((N,2),'f');room=np.zeros_like(fx);bed=np.zeros_like(fx)
source=raw('Space')
def env(start,end,x0,x1,speed,target):
 v=source[round(x0*SR):round(x1*SR)]
 v=sig.resample_poly(v,100,speed,axis=0)
 v=filt(v,38)
 v*=amp(target-db(np.percentile(np.abs(v[::19]),99.65)))
 pos=round((start-1)*SPF);last=round((end-1)*SPF)
 while pos<last:
  z=v[:last-pos].copy()
  if len(z)<SR//4:break
  edge(z,.54,1.04)
  lay(bed,z,pos);pos+=max(SR//3,len(z)-round(.938*SR))
env(-16,623,1.96,12.86,94,-33.8);env(569,947,3.344,12.77,84,-35)
env(901,1187,31.46,41.98,75,-35);env(1141,1718,13.07,27.693,105,-28.5)
env(1667,2349,13.02,27.901,78,-27.5);env(2326,3147,28.411,41.9,97,-36)
env(3110,3483,29.41,41.51,71,-36.5)
edge(bed,1.34,1.68)
def send(x,start,f,level):
 # Small stereo returns are exclusively delayed, filtered portions of the recorded cue.
 inside=f<1168 or 1617<=f<=1660 or f>2341
 if f>=3132:level*=.47
 send=filt(x,3560 if inside else 2300,'lowpass')
 send=filt(send,181)
 for ms,g in ([(27,.084),(47,.096),(91,.062),(141,.045),(247,.031),(348,.018),(502,.009)] if inside else [(51,.042),(105,.054),(189,.027)]):
  lay(room,send[:,::-1 if ms%3 else 1]*(g*level),start+round(ms*48))
notes=[];ducks=np.zeros(math.ceil(N/480),'f')
script=Path('code/cues4.txt').read_text()
for num,ln in enumerate(script.splitlines()):
 if not ln.strip() or ln.strip().startswith('#'):continue
 f,name,lev,pan,spd,*args=ln.split();f=float(f);lev=float(lev);pan=float(pan)/10;spd=int(spd);duck=float(args[0]) if args else 0.
 k,l,p,r=banks[name]
 audio=raw(k)
 pos=round((f-1)*SPF);start=pos-round((p-l)*SR*100/spd)
 wave=audio[round(SR*l):round(SR*r)].copy()
 if spd!=100:wave=sig.resample_poly(wave,100,spd,axis=0)
 wave=filt(wave,transit(k))
 assert peak(wave)>1.e-7,(name,f)
 # Retain the stereo field and preserve center gain. Pass-bys cross the listener.
 rapid=name in {'wallair','flywheel','dive','whip','rise','air','fly','rush','woosh','swift','swoop'}
 attack=max(.004,min((p-l)*.36,.073 if rapid or k=='Beast' else .031))
 edge(wave,attack,.129 if k in {'Force','Silk','Cloth','Relay'} else .244)
 target=lev
 if k=='Relay' and f>1500 and f<1900:target-=1.8
 if name in ('buzz','tick','sounder','chirp','snapline','drop','splat','zip','web','glue'):target-=1.29
 if name in ('breath','pant','sigh') and f>3130:target-=1.1
 if k=='Force' and f<200:target-=1.7
 if k=='Beast' and name=='roar':target-=1.25
 if k=='Cloth' and name in ['cuff','fabric','strap','hide','heartbeatcloth','flex']:target-=1.5
 wave*=amp(target)/peak(wave)
 if rapid:
  u=np.linspace(0,1,len(wave))
  travel=np.interp(u,[0.,.19,.53,1.],[-pan*.93,-pan*.75,pan,pan*1.05])
 else:travel=pan
 wave[:,0]*=np.sqrt(1.-travel);wave[:,1]*=np.sqrt(1.+travel)
 lay(fx,wave,start);send(wave,start,f,1.21 if k in {'Cloth','Beast'} else 1.36)
 y=round(pos/480)
 if duck:
  a,b=max(y-15,0),min(y+78,len(ducks))
  w=duck*np.interp(np.arange(a,b)-y,[-15,-3,0,14,38,78],[0,.88,1,1,.34,0])
  ducks[a:b]=np.maximum(ducks[a:b],w)
 notes.append(dict(frame=f,at_sample=pos,time=round(pos/SR,5),bank=k,edit=name,source_in=l,source_sync=p,source_out=r,speed_pct=spd,pan=pan,peak_setting=lev,dip=duck))
print('EDITED',len(notes),Counter(q['bank'] for q in notes),flush=True)
notes.sort(key=lambda x:x['frame'])
with open(Q/'Cues.csv','w',newline='') as out:
 writer=csv.DictWriter(out,fieldnames=list(notes[0]));writer.writeheader();writer.writerows(notes)
music=read('Score')[:N].copy();assert len(music)==N
edge(music,.042,1.736);music=filt(music,22)
scoreLU=lc(music);music*=amp(-19.35-scoreLU)
# No pitch manipulation of the score. Only ride the mix under hard hits.
music*=np.repeat(np.power(10.,(-ducks/20.)),480)[:N,None]
effects=fx+room+bed
edge(effects,.122,.792)
mix=music+effects
def measure(x):return dict(sample_peak=round(db(peak(x)),3),LUFS_I=round(lc(x),3))
print('PRE',measure(music),measure(fx),measure(bed),measure(mix),flush=True)
def limit(y):
 # Stereo-linked offline 10 ms lookahead per-1ms envelope with a smooth hold and release.
 mx=np.max(np.abs(y),axis=1);a=np.pad(mx,(0,(-len(mx))%48)).reshape(-1,48).max(axis=1)
 request=np.maximum(0,20*np.log10(a+1.e-8)+1.95)
 # Broaden the reductions around peaks so no gap can open between interpolated samples.
 hold=ndi.maximum_filter1d(request,20,origin=0,mode='nearest')
 env=np.maximum(ndi.gaussian_filter1d(hold,2.9),request)
 for i in range(1,len(env)):env[i]=max(env[i],env[i-1]*.9926)
 g=np.power(10.,-.05*np.interp(np.arange(len(y))/48.,np.arange(len(env))+.5,env)).astype('f')
 return g
lu=lc(mix);gain=amp(-15.75-lu)
for it in range(2):
 channel=limit(mix*gain);x=mix*gain*channel[:,None];LU=lc(x)
 if abs(LU+15.75)<.055:break
 if it==0:gain*=amp(-15.75-LU)
tp=truepk(x);pad=amp(min(0.,-1.51-tp));g=(gain*pad)*channel
x=mix*g[:,None];assert np.isfinite(x).all() and peak(x)<.95
stats=measure(x);stats.update(true_peak_x4=round(tp+db(pad),3),samples=N,channels=2,sample_rate=SR,frames=3577,active=3453,seconds=N/SR,samples_per_frame=SPF,fx_edits=len(notes),affected_frames=len(set(q['frame'] for q in notes)),source_count=len(sources),score_LU_raw=scoreLU,max_limit_db=round(-db(channel.min()),2),score=measure(music*g[:,None]),effects=measure(effects*g[:,None]))
print('PROGRAM',stats,flush=True)
master=dest/'Against_the_Glass.wav'
for path,v in ((master,x),(Q/'Score_print.wav',music*g[:,None]),(Q/'Effects_print.wav',effects*g[:,None])):
 sf.write(path,v,SR,subtype='PCM_24')
 assert sf.info(path).frames==N
stats['wav_sha256']=hashlib.sha256(master.read_bytes()).hexdigest()
stats['stems_reconstruct_db']=db(peak(sf.read(master,dtype='f')[0]-sf.read(Q/'Score_print.wav',dtype='f')[0]-sf.read(Q/'Effects_print.wav',dtype='f')[0]))
FF=imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([FF,'-nostdin','-v','error','-n','-i',str(master),'-map','0:a','-c:a','libmp3lame','-q:a','2','-metadata','title=Breakwater | Fight mix','-write_xing','1',str(master.with_suffix('.mp3'))],check=True)
# Decode complete MP3, check gapless length and clip headroom.
data=subprocess.check_output([FF,'-nostdin','-v','error','-i',str(master.with_suffix('.mp3')),'-map','0:a','-f','f32le','-acodec','pcm_f32le','-'])
dec=np.frombuffer(data,'<f4').reshape(-1,2);stats['mp3_samples']=len(dec);stats['mp3_sample_peak']=round(db(peak(dec)),3)
assert len(dec)==N and peak(dec)<1.
(Q/'Program.json').write_text(json.dumps(stats,indent=2))
prepare('Focus',master,Path('review/listen'));print('DUB_OK')
