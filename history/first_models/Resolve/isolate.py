"""Eight fixed model-space coatings, derived only from user-provided footage."""
from guide import *
from scipy.ndimage import binary_fill_holes
STUDIES=[
    (3269,'Face',(190,69,765,470)),(3277,'Face',(173,69,748,470)),(3295,'Face',(169,69,744,470)),
    (3317,'Face',(146,69,721,470)),(3331,'Face',(158,69,733,470)),(3347,'Face',(188,69,763,470)),
    (3295,'Strands',(0,69,960,470)),(3295,'Overhead',(0,69,960,276))]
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
        mid={3269:492,3277:481,3295:474,3317:446,3331:460,3347:492}[frame]
        a=np.zeros_like(mask)
        cv2.fillPoly(a,[np.int32([(mid-268,68),(mid+246,68),(mid+226,227),(mid+190,369),(mid+132,473),
                           (mid-178,473),(mid-224,328),(mid-274,226)])],1)
        mask*=a
    x,y,w,h=box
    rgb=pix[4*y:4*h,4*x:4*w].copy()
    cut=mask[y:h,x:w]
    if y==69:rgb[:4]=rgb[4] # 278-row matte starts halfway through this proxy scanline
    # Feather the outer profile. Preserve gate edges to the exact active height.
    cut=np.pad(cut,((24,24),(24,24)),mode='edge')
    v=cv2.distanceTransform(cut,cv2.DIST_L2,5)[24:-24,24:-24]
    alpha=np.clip((v-.3)/(7. if name!='Face' else 12.),0.,1.)
    # A narrow taper at the original gate prevents hard UV cutoffs as the head moves.
    iy,ix=np.ogrid[:h-y,:w-x]
    fade=np.minimum(np.minimum(iy,h-y-iy-1.),np.minimum(ix,w-x-ix-1.))
    if name=='Face':alpha*=np.clip(fade/6.,0.,1.)
    if name=='Overhead':alpha*=np.clip((h-y-iy-1.)/16.,0.,1.)
    alpha=alpha*alpha*(3.-2.*alpha)
    alpha=cv2.resize(alpha,(rgb.shape[1],rgb.shape[0]))
    a=np.uint8(alpha*255.+.5)
    rgb[a==0]=0
    out=CAPTURE/(name+str(frame)+'.png')
    cv2.imwrite(str(out),np.dstack([rgb,a]),[cv2.IMWRITE_PNG_COMPRESSION,4])
    print('FITTED',out.name,rgb.shape,round(np.mean(a>0),4),flush=True)
if __name__=='__main__':
    for args in STUDIES:build(*args)
