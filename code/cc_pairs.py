"""cc_pairs.py OUTPREFIX PER SEGDIR.. [--at mid|hero] : finished segments beside the reference, one row per shot."""
import sys,glob,json,subprocess
from measure import cv,np,index,CUTS
from concurrent.futures import ThreadPoolExecutor
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();S=index('Original');pre,per=sys.argv[1],int(sys.argv[2]);by={}
for d in sys.argv[3:]:
    for j in glob.glob(d+'/S*.json'):r=json.load(open(j));by[r['first']]=(r,j[:-5]+'.h264')
def one(k):
    r,f=by[k];h=next(c['hero'] for c in CUTS if c['id']==r['shot']);n=min(max(h,r['first']),r['last'])
    b=subprocess.run([FF,'-loglevel','error','-hwaccel','cuda','-i',f,'-vf','crop=3840:1600,scale=480:200:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
    m=np.frombuffer(b,'u1').reshape(-1,200,480,3);g=lambda x:cv.cvtColor(x,cv.COLOR_BGR2GRAY)
    e=float(np.mean([cv.absdiff(g(m[i]),g(S[r['first']-1+i])).mean() for i in range(0,len(m),2)]))
    row=np.hstack([S[n-1],np.full((200,6,3),90,'u1'),m[n-r['first']]]).copy();cv.putText(row,'%02d F%04d  %.1f'%(r['shot'],n,e),(6,192),0,.45,(0,255,255),1,cv.LINE_AA);return r['shot'],e,row
with ThreadPoolExecutor(5) as t:R=list(t.map(one,sorted(by)))
json.dump([(a,round(b,2)) for a,b,_ in R],open(pre+'.json','w'))
for i in range(0,len(R),per):cv.imwrite('%s_%d.jpg'%(pre,i//per+1),np.vstack([q[2] for q in R[i:i+per]]),[1,92])
print('PAIRS',len(R),'mean',round(sum(q[1] for q in R)/len(R),2))
