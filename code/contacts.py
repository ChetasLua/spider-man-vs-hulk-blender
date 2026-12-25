"""Dailies only. Reference and earlier edition never enter any stage or print."""
from measure import *
import argparse
def compensate(a,t):
    a=a.astype('f')/255.;w=t['saturation']
    a=w*a+(1.-w)*np.sum(a*np.array([.114,.587,.299],dtype='f'),axis=2,keepdims=True)
    return np.uint8(255*np.clip(np.stack([np.interp(a[:,:,i],t['x'],t['rgb'][2-i]) for i in range(3)],axis=2),0,1))
def gate(p):
    m=cv.imread(str(p));h,w=m.shape[:2];z=round(w/4.8)
    return cv.resize(m[h//2-z:h//2+z],(480,200),interpolation=cv.INTER_AREA)
def main():
    p=argparse.ArgumentParser();p.add_argument('labels',nargs='+');p.add_argument('--name');p.add_argument('--frames',type=int,nargs='+');p.add_argument('--per',type=int,default=5);p.add_argument('--duo',action='store_true');p.add_argument('--no-trim',action='store_true');p.add_argument('--trim',default='Negative')
    a=p.parse_args();ref=index('Original');old=index('Performance')
    trim=json.load(open('critique/'+a.trim+'/Trim.json'))['shots']
    files={}
    for label in a.labels:
        for path in sorted(Path('work/proof',label).glob('*.png')):files[int(path.stem)]=path
    fr=a.frames or sorted(files)
    name=a.name or a.labels[-1];out=Path('review');out.mkdir(exist_ok=True)
    for page,i0 in enumerate(range(0,len(fr),a.per),1):
        cur=fr[i0:i0+a.per];ncols=2 if a.duo else 3
        sheet=np.full((28+len(cur)*223,486*ncols+6,3),16,np.uint8)
        def text(j,y,msg,ink=(216,221,222)):cv.putText(sheet,msg,(6+486*j,y),cv.FONT_HERSHEY_DUPLEX,.425,ink,1,cv.LINE_AA)
        text(0,18,"REFERENCE   /   uploaded")
        if not a.duo:text(1,18,'PRIOR   /   performance')
        text(ncols-1,18,"OPTIX   /   "+name.upper())
        for row,n in enumerate(cur):
            shot=next(c for c in CUTS if c['start']<=n<=c['end'])
            b=gate(files[n]);b=b if a.no_trim else compensate(b,trim[str(shot['id'])])
            y=26+223*row
            for j,x in enumerate([ref[n-1],b] if a.duo else [ref[n-1],old[n-1],b]):
                sheet[y:y+200,6+j*486:486+j*486]=x
                err=cv.absdiff(cv.cvtColor(x,cv.COLOR_BGR2GRAY),cv.cvtColor(ref[n-1],cv.COLOR_BGR2GRAY)).mean()
                text(j,y+216,('%02d    /    F%04d     %s'%(shot['id'],n,shot['title'])) if j==0 else ('Y %.1f   /   delta %.2f'%(cv.cvtColor(x,cv.COLOR_BGR2GRAY).mean(),err)),(147,197,229))
        f=out/(name+'_%02d.jpg'%page);assert cv.imwrite(str(f),sheet,[cv.IMWRITE_JPEG_QUALITY,95]);print(f)
if __name__=='__main__':main()
