"""Two boundary poses from the local Cornered performance plus selected material samples."""
from guide import *
def seams():
    a=BASE.parent/'Cornered'/'sources'
    index=json.loads((a/'performance.json').read_text())
    file=np.load(a/'performance.npz')
    which=[index['frames'].index(f) for f in (2828,2849)]
    out={k:file[k][which] for k in ['actor0','actor1']}
    out.update(scales=file['scales'],f=np.int32([2828,2849]),bones=np.asarray(index['bones']))
    np.savez_compressed(CAPTURE/'continuity.npz',**out)
def paint(f,name,box,poly,object_id=None):
    file=WORK/('r%d.png'%f)
    if not file.exists():extract(ref,[f],WORK,'r')
    pix=cv2.imread(str(file));assert pix.shape==(2160,3840,3)
    x,y,w,h=box
    alpha=np.zeros((540,960),'uint8')
    for pts in poly:cv2.fillPoly(alpha,[np.asarray(pts,np.int32)],1)
    if object_id is not None:
        mask=CAPTURE/('matte%d.png'%f)
        path=BASE/'../../work/mattes'/('%d.png'%f)
        if not path.is_file():path=mask
        m=cv2.imread(str(path),0);assert m.shape==(401,960)
        if not mask.exists():cv2.imwrite(str(mask),m)
        alpha[69:470]*=np.uint8(m==object_id)
    alpha[:69]=0;alpha[470:]=0
    alpha=alpha[y:h,x:w];alpha[:1]=0;alpha[-1:]=0;alpha[:,:1]=0;alpha[:,-1:]=0
    a=np.clip(cv2.distanceTransform(alpha,cv2.DIST_L2,5)/float(9 if name=='Giant' else 23),0.,1.)
    a=cv2.resize(a*a*(3.-2.*a),((w-x)*4,(h-y)*4))
    color=pix[4*y:4*h,4*x:4*w].copy();color[a==0.]=0
    img=np.dstack([color,np.uint8(255*a+.5)])
    cv2.imwrite(str(CAPTURE/(name+str(f)+'.png')),img,[cv2.IMWRITE_PNG_COMPRESSION,4])
    print(name,f,img.shape,round(np.mean(a>0),3))
if __name__=='__main__':
    seams()
    paint(2829,'Giant',(189,69,659,470),[[(207,111),(420,87),(476,69),(532,69),(591,177),(649,293),(652,401),(546,469),(231,469),(207,253)]],2)
    paint(2841,'Giant',(259,136,597,470),[[(264,197),(311,157),(367,152),(381,268),(468,261),(499,168),(567,189),(597,334),(528,470),(311,470)]],2)
    paint(2841,'Rock',(194,69,659,254),[[(237,70),(632,69),(624,144),(533,211),(428,207),(350,164),(292,146)]])
    paint(2841,'Joists',(0,69,960,449),[[(0,70),(225,71),(288,159),(282,274),(158,244),(2,173)],
        [(562,70),(960,70),(960,437),(837,438),(643,381),(574,329),(583,237)]],0)
    paint(2829,'Pier',(593,107,960,470),[[(630,132),(764,107),(959,112),(959,397),(764,419),(756,337),(671,328),(631,240)]],0)
