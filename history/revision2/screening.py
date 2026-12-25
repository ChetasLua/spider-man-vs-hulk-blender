"""Read-only quality control, outside the Blender render tree.
Identical decoder and resampling for both sides. No crop alignment or optical warping.
A blinded set including negative controls. The separate answer card is not shown to the reviewer.
"""
from measure import *
import random,secrets,math,argparse
ap=argparse.ArgumentParser();ap.add_argument('--label',required=True);ap.add_argument('--final',action='store_true');ap.add_argument('--score',type=str)
opt=ap.parse_args()
dest=QA/'Screening'/opt.label;dest.mkdir(parents=True,exist_ok=True)
key=dest/'Reveal.json'
def save(img,filename):assert cv.imwrite(str(dest/filename),img,[cv.IMWRITE_JPEG_QUALITY,96])
def readscore():
    table=json.load(open(key))
    response=opt.score.replace(' ','').upper();assert len(response)==len(table)
    report=[]
    for answer,m in zip(response,table):
        assert answer in 'ABUCRN'
        report.append(dict(m,response=answer,correct=answer==m['reference']))
    actual=[q for q in report if q['reference'] in 'AB']
    right=sum(q['correct'] for q in actual)
    stats=dict(interleaved=len(actual),correct_reference=right,controls=len(report)-len(actual),controls_correct=sum(q['correct'] for q in report)-right,rows=report)
    (dest/'Review.json').write_text(json.dumps(stats,indent=2))
    print('BLIND',right,len(actual),'controls',stats['controls_correct'],stats['controls'])
    return
def group(a,b):
    w=480;h=200
    panel=np.full((5*221+33,2*w+24,3),15,np.uint8)
    for x,k in [(9,'A'),(w+18,'B')]:cv.putText(panel,k,(x,20),cv.FONT_HERSHEY_DUPLEX,.54,(192,216,218),1,cv.LINE_AA)
    return panel
def test():
    assert not key.exists(),dest
    original=index('Original');old=index('Before')
    rng=random.Random(secrets.randbits(50));meta=[]
    if opt.final:
        candidate=index('Revised')
        anchors=[78,188,486,584,707,789,1030,1121,1309,1466,1578,1641,1711,1838,1882,1942,2058,2195,2278,2317,2451,2497,2608,2788,2929,3073,3152,3226,3300,3408]
        for f in anchors:meta.append((f,candidate[f-1]))
    else:
        cache={}
        for p in sorted(Path('delivery/Native').glob('*/Print.json')):
            q=json.load(open(p));clip=p.parent.with_suffix('.mp4')
            if not clip.is_file():continue
            chosen=sorted(set([c['hero'] for c in CUTS if q['first']<=c['hero']<=q['last']] or [(q['first']+q['last'])//2]))
            cache[q['name']]=(q,clip,chosen)
        prefer=['WindowGPU','LookUp','Slam','Ride','Burst_A','Corridor_A','Clap','Catch','Relay','Reseat','Mask','Tether','Breach','Strain','Crush','Slab','Pressure1','Snarl','Reflection','Resolve','End','Recovery','Gauntlet','Glance','Regency','Counter','Cornered','Detect','Burst_B','Fall']
        for n in prefer:
            if n not in cache:continue
            q,clip,chosen=cache[n];f=rng.choice(chosen)
            for i,p in enumerate(movie(clip)):
                if f==q['first']+i:meta.append((f,p.copy()))
        print('READY',len(meta),flush=True)
    assert len(meta)>=15
    rng.shuffle(meta);n=30 if len(meta)>=30 else 25 if len(meta)>=25 else 20 if len(meta)>=20 else 15
    controls=['R','N']*(n//10);pairs=['A','B']*((n-len(controls))//2)
    states=(pairs+controls+['A'])[:n];rng.shuffle(states)
    table=[];board=None
    for i,(f,view) in enumerate(meta[:n]):
        answer=states[i];src=original[f-1];k=i%5
        if k==0:board=group(src,view)
        y=27+k*221
        for x,im in [(8,src if answer in 'AR' else view),(496,src if answer in 'BR' else view)]:
            board[y:y+200,x:x+480]=im
        cv.putText(board,'%02d'%(i+1),(10,y+216),cv.FONT_HERSHEY_DUPLEX,.41,(182,194,202),1,cv.LINE_AA)
        if k==4:save(board,'Card_%02d.jpg'%(i//5+1))
        table.append(dict(card=i//5+1,row=i+1,frame=f,reference=answer))
    key.write_text(json.dumps(table,indent=2))
    print('CARDS',n//5,'ROWS',n,flush=True)
if __name__=='__main__':
    if opt.score:readscore()
    else:test()
