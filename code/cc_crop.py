import sys,subprocess
from measure import cv,np
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();seg,first,n,x,y,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),sys.argv[6]
def g(p,t,pre=[]):
    b=subprocess.run([FF,'-loglevel','error','-nostdin',*pre,'-i',p,'-an','-vf','select=eq(n\\,%d)'%t if not pre else 'null','-frames:v','1','-f','image2pipe','-c:v','png','-'],capture_output=True).stdout
    return cv.imdecode(np.frombuffer(b,'u1'),1)
a=g('work/measure/Original.mp4',0,['-ss','%.7f'%((n-1)*1001/24000)]);b=g(seg,n-first)
c=lambda m:m[y:y+620,x:x+740]
cv.imwrite(out,np.hstack([c(a),c(b)]),[1,95]);print(a.shape,b.shape)
