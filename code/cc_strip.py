"""cc_strip.py OUT FILM first last : reference row above, film row below."""
import sys,subprocess
from measure import cv,np
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();o,film,a,b=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
def fr(p,n):
    d=subprocess.run([FF,'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i',p,'-an','-frames:v','1','-vf','crop=3840:1600,scale=400:-2:flags=area','-f','image2pipe','-c:v','png','-'],capture_output=True).stdout
    m=cv.imdecode(np.frombuffer(d,'u1'),1);print(p[-12:],n,round(float(m.mean()),2));return cv.putText(m,str(n),(8,24),0,.6,(0,255,255),1)
cv.imwrite(o,np.vstack([np.hstack([fr(p,n) for n in range(a,b+1)]) for p in ('work/measure/Original.mp4',film)]),[1,90])
