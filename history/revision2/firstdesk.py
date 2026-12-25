from measure import *
from solver import frame
d=QA/'MotionDesk';d.mkdir(exist_ok=True)
src=index('Original');test=index('Interim')
def pairs(frames,name,folder=None):
    for row in range(0,len(frames),7):
        part=frames[row:row+7];buf=np.full((224*len(part),982,3),17,'u1')
        for j,f in enumerate(part):
            y=j*224+19
            cp=test[f-1] if not folder else frame(folder/('%04d.png'%f))
            cv.putText(buf,'REFERENCE    /    %04d'%f,(9,y-4),cv.FONT_HERSHEY_DUPLEX,.45,(163,202,221),1,cv.LINE_AA)
            cv.putText(buf,'CG    /    %04d'%f,(495,y-4),cv.FONT_HERSHEY_DUPLEX,.45,(163,202,221),1,cv.LINE_AA)
            buf[y:y+200,8:488]=src[f-1];buf[y:y+200,494:974]=cp
        cv.imwrite(str(d/('%s_%02d.jpg'%(name,row//7+1))),buf,[1,95])
pairs([1,6,12,18,24,30,36,44,52,56,60,65,70,74,78,82,85,88,93,99,105,111,116,119,122,126,128,131],'Window')
