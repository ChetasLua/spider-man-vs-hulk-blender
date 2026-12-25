"""Blind temporal strips for the critic. This file only prepares review material;
it never executes inside Blender. Two stacks per board, four moments per stack.
The release grade, field of view and decode remain unadjusted.
"""
from measure import *
import secrets,random,argparse
def build(label):
    out=QA/'Screening'/label;out.mkdir(parents=True,exist_ok=True)
    ans=out/'Reveal.json'
    assert not ans.exists()
    rng=random.Random(secrets.randbits(52))
    # This set tests movement through and shortly after contact, at fixed spacing
    # within each pair. Different cameras are deliberately NOT cut together.
    cues=[
      (304,4),(491,5),(560,3),(1153,4),(1208,5),(1518,6),
      (1728,8),(1880,4),(2037,5),(2126,4),(2298,4),(2594,3),
      (2834,4),(2927,6),(3141,10),(3295,9)]
    src=index('Original');view=index('Revised')
    rng.shuffle(cues);per=['A','B']*6+['R','N']*2;rng.shuffle(per)
    def txt(text,x,y):
        cv.putText(board,text,(x,y),cv.FONT_HERSHEY_DUPLEX,.508,(179,209,225),1,cv.LINE_AA)
    table=[]
    for i,((base,step),key) in enumerate(zip(cues,per)):
        if i%2==0:
            board=np.full((772,1490,3),(13,15,17),np.uint8)
        y=i%2*384
        txt('PAIR    %02d        /        +%02d FRAMES PER COLUMN'%(i+1,step),12,y+22)
        pts=[base+k*step for k in range(4)]
        for j,side in enumerate([src if key in 'AR' else view,src if key in 'BR' else view]):
            v=y+35+j*168;txt('AB'[j],12,v+81)
            for k,f in enumerate(pts):
                u=35+364*k
                board[v:v+150,u:u+360]=cv.resize(side[f-1],(360,150),interpolation=cv.INTER_AREA)
        if i%2:cv.imwrite(str(out/('Card_%02d.jpg'%(i//2+1))),board,[1,97])
        table.append(dict(card=i//2+1,row=i+1,frame=base,timestamps=pts,reference=key))
    ans.write_text(json.dumps(table,indent=2))
    print('PROGRESSION',len(cues),'pairs',flush=True)
if __name__=='__main__':build(sys.argv[1])
