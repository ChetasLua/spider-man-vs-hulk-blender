"""Extract selected skin/suit swatches from the supplied film, never an entire frame."""
from guide import *
from scipy.ndimage import binary_fill_holes
# Separate chest and face cutouts. Hero head color varies by yaw and has four anchors.
def matter(frame):
    file=BASE/'../../work/mattes'/('%d.png'%frame)
    local=CAPTURE/('shape%d.png'%frame)
    if not file.exists():file=local
    mask=cv2.imread(str(file),0)
    assert mask is not None and mask.shape==(401,960)
    if not local.exists():cv2.imwrite(str(local),mask)
    return np.pad(binary_fill_holes(mask==1),((69,70),(0,0))).astype('uint8')
def make(frame,box,poly=None,role='face'):
    raw=WORK/('r%d.png'%frame)
    if not raw.exists():extract(ref,[frame],WORK,'r')
    frame_rgb=cv2.imread(str(raw),cv2.IMREAD_COLOR)
    assert frame_rgb.shape==(2160,3840,3)
    x,y,r,b=box
    pix=frame_rgb[4*y:4*b,4*x:4*r].copy()
    a=matter(frame)
    if role=='masonry':
        a=1-a
    if poly:
        f=np.zeros_like(a)
        for part in poly:cv2.fillPoly(f,[np.int32(part)],1)
        a*=f
    if role=='masonry':
        a[:69]=0;a[470:]=0
    a=a[y:b,x:r];a[0]=0;a[-1]=0;a[:,0]=0;a[:,-1]=0
    dist=cv2.distanceTransform(a,cv2.DIST_L2,5)
    fade=12. if role=='face' else 17.
    amt=np.clip((dist-1.)/fade,0.,1.)
    alpha=cv2.resize(amt*amt*(3.-2.*amt),(pix.shape[1],pix.shape[0]))
    alpha=np.minimum(alpha,np.clip((253.-np.max(pix,axis=-1))/31.,0.,1.))
    alpha=np.uint8(255.*alpha+.5)
    pix[alpha==0]=0
    img=np.dstack([pix,alpha])
    cv2.imwrite(str(CAPTURE/('%s%d.png'%(role,frame))),img,[cv2.IMWRITE_PNG_COMPRESSION,5])
    print(role,frame,box,img.shape,flush=True)
if __name__=='__main__':
    # One frontal finish and three distinct 3/4 angles, not an image sequence.
    make(2702,(245,155,509,468),[[(254,151),(500,156),(498,315),(405,445),(290,464),(264,389)]])
    make(2709,(399,69,682,270),[[(401,70),(679,69),(649,229),(603,262),(483,237),(404,154)]])
    make(2716,(335,119,602,454),[[(344,131),(597,128),(588,277),(504,426),(423,451),(338,312)]])
    make(2737,(344,69,651,448),[[(345,71),(650,69),(643,288),(581,392),(497,444),(388,421),(356,314)]])
    make(2709,(264,138,960,470),[[(299,238),(466,190),(524,247),(627,257),(660,151),(850,146),(957,191),(959,469),(280,467)]],'chest')
    make(2737,(196,291,960,470),[[(206,372),(352,334),(459,437),(529,423),(591,316),(945,305),(959,470),(196,470)]],'chest')
    make(2746,(0,69,960,470),[[(0,70),(349,69),(368,293),(302,394),(171,466),(0,434)],[(541,69),(960,69),(960,447),(868,411),(702,340),(625,304),(665,179)]],'masonry')

