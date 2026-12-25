"""Enlargements for direction only. Never used in Cycles or program edit."""
from measure import *
from concurrent.futures import ThreadPoolExecutor
def zoom(n):
    t=(n-1)*1001/24000
    path=Path('review/glass');path.mkdir(parents=True,exist_ok=True)
    dst=path/('Source_%04d.jpg'%n)
    if dst.exists():return
    cmd=[FF,'-nostdin','-loglevel','error','-threads','4','-ss','%.8f'%t,'-i',str(WORK/'Original.mp4'),'-map','0:v:0','-an','-sn','-filter_threads','2','-frames:v','1','-vf','crop=3840:1600:0:280,scale=1632:680:flags=lanczos:in_color_matrix=bt709:out_range=full','-f','rawvideo','-pix_fmt','bgr24','-']
    b=subprocess.check_output(cmd);rgb=np.frombuffer(b,dtype=np.uint8).reshape(680,1632,3)
    err=cv.absdiff(cv.resize(rgb,(W,H),interpolation=cv.INTER_AREA),ref[n-1]).mean()
    assert cv.imwrite(str(dst),rgb,[cv.IMWRITE_JPEG_QUALITY,97])
    print(n,round(err,2),flush=True)
if __name__=='__main__':
    ref=index('Original')
    list(ThreadPoolExecutor(3).map(zoom,map(int,sys.argv[1:])))
