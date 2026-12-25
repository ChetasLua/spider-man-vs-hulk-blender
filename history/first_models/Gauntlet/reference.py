"""Extract viewfinder thumbnails and full-res reference only from the local attachment."""
from pathlib import Path
import cv2,numpy as np,sys
cv2.setNumThreads(2)
B=Path(__file__).resolve().parent
build=B/"build";build.mkdir(exist_ok=True)
proxy=B/'../../work/analysis_960.mp4'
source=B/'../../../Spider-Man-vs-Hulk_4K_QuickTime.mp4'
def extract(file,frames,name):
    try:
        cap=cv2.VideoCapture(str(file),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,3])
        if not cap.isOpened():cap=cv2.VideoCapture(str(file))
    except Exception:cap=cv2.VideoCapture(str(file))
    nextf=1
    for f in sorted(set(frames)):
        path=build/(name+str(f)+'.png')
        if path.exists():continue
        if f<nextf or f-nextf>70:
            cap.set(cv2.CAP_PROP_POS_FRAMES,f-1);nextf=f
        while nextf<f:
            assert cap.grab()
            nextf+=1
        ok,a=cap.read();nextf+=1
        assert ok
        cv2.imwrite(str(path),a,[cv2.IMWRITE_PNG_COMPRESSION,1])
    cap.release()
def board(name,frames,cols=3,width=392,gamma=.72):
    extract(proxy,frames,'f')
    out=[]
    for f in frames:
        a=cv2.imread(str(build/('f'+str(f)+'.png')))
        a=cv2.resize(a[69:471],(width,round(402*width/960)),interpolation=cv2.INTER_AREA)
        a=cv2.LUT(a,np.uint8(np.clip(255*(np.arange(256)/255.)**gamma,0.,255.)))
        cv2.rectangle(a,(0,0),(48,20),(12,14,15),-1)
        cv2.putText(a,str(f),(3,15),cv2.FONT_HERSHEY_SIMPLEX,.46,(48,224,250),1,cv2.LINE_AA)
        out.append(a)
    while len(out)%cols:out.append(out[0]*0)
    cv2.imwrite(str(build/(name+'.jpg')),np.vstack([np.hstack(out[i:i+cols]) for i in range(0,len(out),cols)]),[cv2.IMWRITE_JPEG_QUALITY,96])
if __name__=='__main__':
    if len(sys.argv)>1:
        extract(source,[int(f) for f in sys.argv[1:]],'r')
    else:
        board("A",[1075,1081,1087,1096,1105,1118,1120,1130,1138,1142,1145,1147,1149,1150,1151,1154,1159,1163])
        board("B",[1166,1895,1912,2228,2250,2278,2288,2290,2567,2580,2597,2604,2654,2687,2737,2759,2794,2800])

