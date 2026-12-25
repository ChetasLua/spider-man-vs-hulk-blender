"""Make matched proof sheets, with the source read only from the measurement station."""
from measure import *
from solver import frame
def proof(takes):
    original=index('Original');old=index('Interim') if (QA/'Interim').exists() else index('Before')
    for name in takes:
        hold=Path('critique/Approval')/name
        trials=Path('work/probes')/name
        current=sorted(hold.glob('????.png')) if hold.is_dir() else []
        if not current:current=sorted(trials.glob('????.png'))
        if not current:continue
        folder=QA/'Boards';folder.mkdir(exist_ok=True)
        lines=[]
        for u in range(0,len(current),5):
            selected=current[u:u+5]
            table=np.full((27+len(selected)*224,1464,3),15,np.uint8)
            for i,title in enumerate(['SOURCE   /   01','PREVIOUS   /   02','PHYSICAL   /   03']):
                cv.putText(table,title,(i*486+8,17),cv.FONT_HERSHEY_SIMPLEX,.438,(113,196,233),1,cv.LINE_AA)
            for i,p in enumerate(selected):
                f=int(p.stem);top=i*224+23
                im=frame(p);orig=original[f-1];before=old[f-1]
                for col,r in enumerate([orig,before,im]):table[top:top+200,8+486*col:488+486*col]=r
                def gap(w):
                    ref=cv.cvtColor(orig,cv.COLOR_BGR2GRAY)
                    q=cv.cvtColor(w,cv.COLOR_BGR2GRAY)
                    return round(cv.mean(cv.absdiff(ref,q))[0],3)
                score=dict(take=name,frame=f,first=gap(before),latest=gap(im),luma=round(im.mean(),2))
                lines.append(score);print('PAIR',name,f,score['first'],score['latest'],score['luma'],flush=True)
                cv.putText(table,'Frame %04d    /    %s'%(f,name),(9,top+216),cv.FONT_HERSHEY_SIMPLEX,.417,(199,196,189),1,cv.LINE_AA)
            cv.imwrite(str(folder/('%s_%02d.jpg'%(name,u//5+1))),table,[1,95])
        (folder/(name+'.json')).write_text(json.dumps(lines,indent=2))
if __name__=='__main__':proof(sys.argv[1:])
