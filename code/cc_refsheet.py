"""reference stills with a 480x200 ruler: cc_refsheet.py NAME f1 f2 ..  (looking and measuring only)"""
import sys,subprocess,cv2 as cv,numpy as np,imageio_ffmpeg
out=[]
for n in map(int,sys.argv[2:]):
    raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-nostdin','-ss','%.7f'%((n-1)*1001/24000),'-i','work/measure/Original.mp4','-an','-frames:v','1','-f','image2pipe','-c:v','png','-'],capture_output=True).stdout
    r=cv.imdecode(np.frombuffer(raw,'u1'),1);h=r.shape[0];z=round(r.shape[1]/4.8);r=cv.resize(r[h//2-z:h//2+z],(960,400),interpolation=cv.INTER_AREA)
    for x in range(0,960,100):cv.line(r,(x,0),(x,6 if x%200 else 14),(0,255,255),1);cv.putText(r,str(x//2),(x+2,24),0,.35,(0,255,255),1)
    for y in range(0,400,100):cv.line(r,(0,y),(14,y),(0,255,255),1);cv.putText(r,str(y//2),(2,y+12),0,.35,(0,255,255),1)
    cv.putText(r,'F%d'%n,(880,390),0,.6,(0,255,255),2);out.append(r)
if len(out)%2:out.append(out[-1]*0)
cv.imwrite('review/Ref_%s.jpg'%sys.argv[1],np.vstack([np.hstack(out[i:i+2]) for i in range(0,len(out),2)]),[1,88])
