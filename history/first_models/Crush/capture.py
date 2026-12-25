"""Extract three isolated optical guides from the user's uploaded clip for UV registration on real meshes."""
from source import *
# Proxy crop boundaries, x0,y0,x1,y1. No material contains an entire frame.
def make(f,box,polys,object_id,feather,lights=False):
    path=WORK/('r%d.png'%f)
    if not path.exists():extract(ref,[f],WORK,'r')
    img=cv2.imread(str(path))
    assert img.shape[:2]==(2160,3840)
    fit=np.zeros((540,960),np.uint8)
    for poly in polys:cv2.fillPoly(fit,[np.int32(poly)],255)
    base=BASE/'../../work/mattes'/('%d.png'%f)
    if not base.exists():
        base=CAPTURE/('%d_matte.png'%f)
    matte=cv2.imread(str(base),cv2.IMREAD_GRAYSCALE)
    assert matte is not None and matte.shape==(401,960)
    cv2.imwrite(str(CAPTURE/('%d_matte.png'%f)),matte)
    fit[:69]=0;fit[470:]=0
    fit[69:470][matte!=object_id]=0
    if f==2778:
        secondary=BASE/'../../work/secondary'/'2778.png'
        if not secondary.exists():secondary=CAPTURE/'2778_metal.png'
        metal=cv2.imread(str(secondary),cv2.IMREAD_GRAYSCALE)
        cv2.imwrite(str(CAPTURE/'2778_metal.png'),metal)
        fit[69:470][metal==3]=0
    x,y,w,h=[v*4 for v in box]
    rgb=img[y:h,x:w].copy()
    dist=cv2.distanceTransform(fit,cv2.DIST_L2,5)
    alpha=np.clip((dist-1.)/float(feather),0,1)
    alpha=alpha*alpha*(3.-2.*alpha)
    alpha=cv2.resize(alpha[box[1]:box[3],box[0]:box[2]],(w-x,h-y),interpolation=cv2.INTER_LINEAR)
    # Never bake a hot moving spark or a bright electrical streak into the pores.
    if lights:
        cap=np.max(rgb,axis=2)
        alpha*=np.clip((234.-cap)/54.,0.,1.)
    # Taper edges not bounded by a silhouette inside the source (avoid hard UV borders).
    u,v=np.meshgrid(np.linspace(0.,1.,alpha.shape[1],dtype='f'),np.linspace(0.,1.,alpha.shape[0],dtype='f'))
    gate=np.clip(np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))*(13. if f!=2778 else 18.),0,1.)
    alpha*=gate*gate*(3.-2.*gate)
    alpha=np.uint8(255.*alpha+.5)
    rgb[alpha==0]=0
    plate=np.dstack([rgb,alpha])
    cv2.imwrite(str(CAPTURE/('paint%d.png'%f)),plate,[cv2.IMWRITE_PNG_COMPRESSION,5])
    print('SURFACE',f,plate.shape,round(np.mean(alpha>0),3),flush=True)
if __name__=='__main__':
    make(2747,(15,69,956,446),
       [[(14,368),(105,248),(247,186),(389,151),(401,80),(437,66),(717,65),(726,185),(919,280),(953,383),(939,446),
       (690,435),(676,349),(619,324),(598,299),(568,288),(540,281),(500,311),(441,321),(408,331),(332,306),
       (275,294),(211,291),(159,313),(111,347)]],2,39,True)
    make(2778,(0,69,636,470),[
       [(6,72),(181,69),(238,143),(263,237),(239,275),(205,297),(159,277),(82,227),(34,175)],
       [(196,68),(370,68),(391,147),(378,205),(343,236),(302,233),(264,192),(233,152)],
       [(464,69),(602,68),(583,133),(554,191),(500,212),(458,192),(444,136)],
       [(0,143),(47,174),(43,238),(104,291),(203,344),(268,413),(259,449),(218,462),(99,436),(5,379)]],2,22,True)
    make(2794,(531,168,960,470),[
       [(559,188),(757,188),(809,337),(958,337),(959,465),(614,468),(540,399),(539,217)]],1,25)

