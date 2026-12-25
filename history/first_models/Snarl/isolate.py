"""Six fixed model-space coatings, derived only from user-provided footage."""
from guide import *
from scipy.ndimage import binary_fill_holes
STUDIES=[
    (3134,'Face',(189,69,741,470)),(3143,'Face',(136,69,724,470)),
    (3169,'Face',(154,69,750,470)),(3186,'Face',(187,69,767,470)),
    (3143,'Strands',(0,69,960,470)),(3143,'Overhead',(0,69,960,321))]
def raw(frame):
    path=WORK/('r%d.png'%frame)
    if not path.exists():extract(ref,[frame],WORK,'r')
    pix=cv2.imread(str(path));assert pix.shape==(2160,3840,3)
    local=CAPTURE/('contour%d.png'%frame)
    file=BASE/'../../work/mattes'/('%d.png'%frame)
    if not file.exists():file=local
    mask=cv2.imread(str(file),0);assert mask.shape==(401,960)
    if not local.exists():cv2.imwrite(str(local),mask)
    mask=np.pad(binary_fill_holes(mask==2),((69,70),(0,0))).astype('uint8')
    return pix,mask
def build(frame,name,box):
    pix,mask=raw(frame)
    if name=='Overhead':
        mask=1-mask;mask[:69]=0;mask[470:]=0
    elif name=='Strands':
        cv2.fillPoly(mask,[np.int32([(187,71),(213,219),(284,388),(332,471),(538,471),(628,379),(655,292),(675,116),(707,69)])],0)
    elif name=='Face':
        mid={3134:465,3143:448,3169:451,3186:506}[frame]
        a=np.zeros_like(mask)
        cv2.fillPoly(a,[np.int32([(mid-268,68),(mid+246,68),(mid+226,227),(mid+190,369),(mid+132,473),
                           (mid-171,473),(mid-224,328),(mid-274,226)])],1)
        mask*=a
    x,y,w,h=box
    rgb=pix[4*y:4*h,4*x:4*w].copy()
    cut=mask[y:h,x:w]
    # Feather the outer profile. Preserve gate edges to the exact active height.
    cut=np.pad(cut,((24,24),(24,24)),mode='edge')
    v=cv2.distanceTransform(cut,cv2.DIST_L2,5)[24:-24,24:-24]
    alpha=np.clip((v-.3)/(7. if name!='Face' else 12.),0.,1.)
    # A narrow taper at the original gate prevents hard UV cutoffs as the head moves.
    iy,ix=np.ogrid[:h-y,:w-x]
    fade=np.minimum(np.minimum(iy,h-y-iy-1.),np.minimum(ix,w-x-ix-1.))
    alpha*=np.clip(fade/(32. if name!='Overhead' else 14.),0.,1.)
    alpha=alpha*alpha*(3.-2.*alpha)
    alpha=cv2.resize(alpha,(rgb.shape[1],rgb.shape[0]))
    a=np.uint8(alpha*255.+.5)
    rgb[a==0]=0
    out=CAPTURE/(name+str(frame)+'.png')
    cv2.imwrite(str(out),np.dstack([rgb,a]),[cv2.IMWRITE_PNG_COMPRESSION,4])
    print('FITTED',out.name,rgb.shape,round(np.mean(a>0),4),flush=True)
if __name__=='__main__':
    for args in STUDIES:build(*args)
