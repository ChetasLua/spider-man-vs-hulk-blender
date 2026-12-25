"""cc_sheet.py OUT STEP SEG.. : every STEPth frame of finished segments, numbered, for looking at motion."""
import sys,subprocess
from measure import cv,np
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe();out,st=sys.argv[1],int(sys.argv[2]);T=[];C=6
for p in sys.argv[3:]:
    a=int(p.split('_')[-2])
    b=subprocess.run([FF,'-loglevel','error','-hwaccel','cuda','-i',p,'-vf','crop=3840:1600,scale=320:134:flags=area','-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
    m=np.frombuffer(b,'u1').reshape(-1,134,320,3)
    for i in range(0,len(m),st):
        q=m[i].copy();cv.putText(q,str(a+i),(4,14),0,.42,(0,255,255),1,cv.LINE_AA);T.append(q)
while len(T)%C:T.append(np.zeros((134,320,3),'u1'))
cv.imwrite(out,np.vstack([np.hstack(T[i:i+C]) for i in range(0,len(T),C)]),[1,90]);print(out,len(T))
