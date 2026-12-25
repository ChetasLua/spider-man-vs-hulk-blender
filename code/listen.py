"""Build short verification-only downmixes of plugin assets, keep masters lossless."""
from pathlib import Path
import sys,json,numpy as np,soundfile as sf,scipy.signal as signal
def prepare(name,p,d):
    x,sr=sf.read(p,dtype='float32',always_2d=True);assert sr==48000
    y=x.mean(axis=1,dtype='float64');lev=np.abs(y[:len(y)//480*480].reshape(-1,480))
    energy=20*np.log10(1e-8+np.sqrt(np.mean(lev**2,axis=1)))
    gain=20*np.log10(1e-8+np.abs(x).max())
    print('%8s %5.1fs pk %5.1f dBFS percentiles:'%(name,len(x)/sr,gain),np.percentile(energy,[1,20,70,95,99.9]).round(1))
    a=signal.resample_poly(y,1,3);result=[]
    for no,start in enumerate(range(0,len(a),9*16000)):
        if no and len(a)-start<16000*.60:continue
        f=d/('%s_%02d.wav'%(name,no));z=a[start:start+155200]
        sf.write(f,z,16000);result.append(str(f))
    np.save(d/(name+'_level.npy'),energy)
    return result
if __name__=='__main__':
    d=Path('review/listen');d.mkdir(parents=True,exist_ok=True)
    mapping=json.load(open('audio/Source_map.json'))
    items={k:v['path'] for k,v in mapping.items()} if len(sys.argv)==1 else dict(zip(sys.argv[1::2],sys.argv[2::2]))
    print('preview',len([f for name,p in items.items() for f in prepare(name,p,d)]))
