"""pairview.py LABEL f1 f2 .. : big stacked pairs. Reference on top, graded proof below. Review only."""
import sys,subprocess,json
from contacts import *
import imageio_ffmpeg
lab=sys.argv[1];W=1500
trim=json.load(open('critique/Fresnel/Trim.json'))['shots']
for n in map(int,sys.argv[2:]):
    p=Path('work/proof')/lab/('%04d.png'%n)
    if not p.is_file():print('missing',p);continue
    m=cv.imread(str(p));h,w=m.shape[:2];z=round(w/4.8);m=m[h//2-z:h//2+z]
    H=round(W*m.shape[0]/m.shape[1])
    m=cv.resize(m,(W,H),interpolation=cv.INTER_AREA if w>W else cv.INTER_CUBIC)
    shot=next(c for c in CUTS if c['start']<=n<=c['end']);m=compensate(m,trim[str(shot['id'])])
    raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i','work/measure/Original.mp4','-an','-frames:v','1','-f','image2pipe','-c:v','png','-'],capture_output=True).stdout
    r=cv.imdecode(np.frombuffer(raw,'u1'),1);hh=r.shape[0];zz=round(r.shape[1]/4.8);r=cv.resize(r[hh//2-zz:hh//2+zz],(W,H),interpolation=cv.INTER_AREA)
    o='review/%s_big_%04d.jpg'%(lab,n);cv.imwrite(o,np.vstack([r,np.full((8,W,3),255,'u1'),m]),[1,92]);print(o)
