"""Full-size spot checks. Read paired frames from the camera aperture, never resize.
UHD screening crops and measurements are forensic outputs, not Blender inputs."""
from measure import *
import secrets,random,math
root=Path('/tmp/r2-uhd-QA')
root.mkdir(parents=True,exist_ok=True)
# Fixed workprint positions for full-size crop probes in the delivered 3840 x 1600 gate.
SET={1:(.697,.404),2:(.53,.54),9:(.57,.53),11:(.49,.43),14:(.60,.48),
     21:(.402,.50),42:(.496,.43),47:(.366,.48),53:(.45,.52),56:(.494,.388),
     60:(.445,.57),62:(.49,.46),65:(.65,.46),66:(.47,.42),67:(.557,.51),69:(.584,.36)}
def stills(moviepath):
    select='select='+ '+'.join('eq(n\\,%s)'%(s['hero']-1) for s in CUTS)
    filt=select+',crop=3840:1600:0:280,scale=iw:ih:in_color_matrix=bt709:out_range=full'
    cmd=[FF,'-nostdin','-loglevel','error','-xerror','-threads','5','-i',str(moviepath),'-map','0:v:0','-an','-sn',
          '-filter_threads','2','-vf',filt,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','bgr24','-']
    size=3840*1600*3;buffer=bytearray(size)
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,bufsize=2**20) as p:
        for s in CUTS:
            assert p.stdout.readinto(buffer)==size,s['id']
            yield s,np.frombuffer(buffer,dtype='u1').reshape(1600,3840,3)
        assert not p.stdout.read(1)
        assert p.wait()==0
def reference():
    src=WORK/'Original.mp4'
    start=time.time()
    for s,v in stills(src):
        sid=s['id']
        a=v if sid in SET else cv.cvtColor(v,cv.COLOR_BGR2GRAY)
        np.save(root/f'{sid}.npy',a)
        if sid%15==0:print('REF_DETAIL',sid,round(time.time()-start,2),flush=True)
    print('UHD_READY',len(CUTS),round(time.time()-start,2),flush=True)
def test(lab):
    dest=QA/'Screening'/lab;dest.mkdir(parents=True,exist_ok=True)
    assert not (dest/'Reveal.json').exists()
    movie=Path('delivery/Native_Remaster_4K.mp4')
    start=time.time();result=[];cuts={}
    for s,b in stills(movie):
        i=s['id'];f=s['hero'];a=np.load(root/f'{i}.npy',allow_pickle=False)
        if i in SET:
            x=round(SET[i][0]*3840)-340;y=round(SET[i][1]*1600)-179
            cuts[i]=[v[y:y+358,x:x+680].copy() for v in (a,b)]
            a=cv.cvtColor(a,cv.COLOR_BGR2GRAY)
        q=cv.cvtColor(b,cv.COLOR_BGR2GRAY)
        diff=cv.absdiff(a,q);mae=float(cv.mean(diff)[0]);rmse=cv.norm(a,q,cv.NORM_L2)/math.sqrt(1600*3840)
        psnr=20.*math.log10(255./max(1e-9,rmse))
        result.append(dict(shot=i,frame=f,luma_mae=round(mae,4),luma_rmse=round(rmse,4),psnr_db=round(psnr,3)))
        if i%15==0:print('DETAIL',i,round(time.time()-start,2),flush=True)
    rng=random.Random(secrets.randbits(61));series=list(SET);rng.shuffle(series)
    keys=list('AB'*6+'NNRR');rng.shuffle(keys);record=[]
    for j,(sid,k) in enumerate(zip(series,keys)):
        if j%2==0:
            board=np.full((811,1396,3),(23,21,19),dtype='u1')
            for left,x in [('A',10),('B',705)]:cv.putText(board,left,(x,23),cv.FONT_HERSHEY_DUPLEX,.55,(157,209,238),1,cv.LINE_AA)
        y=32+(j%2)*389
        for x,data in [(10,cuts[sid][0 if k in 'AR' else 1]),(705,cuts[sid][0 if k in 'BR' else 1])]:
            assert data.shape==(358,680,3)
            board[y:y+358,x:x+680]=data
        cv.putText(board,'PAIR   %02d     /     1 : 1  CROP'%(j+1),(11,y+378),cv.FONT_HERSHEY_DUPLEX,.43,(162,187,195),1,cv.LINE_AA)
        if j%2:assert cv.imwrite(str(dest/('Card_%02d.jpg'%(j//2+1))),board,[1,98])
        record.append(dict(card=j//2+1,row=j+1,frame=CUTS[sid-1]['hero'],source_gate_crop=[round(SET[sid][0]*3840)-340,round(SET[sid][1]*1600)-179,680,358],reference=k))
    (dest/'Reveal.json').write_text(json.dumps(record,indent=2))
    means={k:round(float(np.mean([v[k] for v in result])),4) for k in ('luma_mae','luma_rmse','psnr_db')}
    (QA/'UHD_samples.json').write_text(json.dumps(dict(method='69 hero frames (one per shot) in the source and decoded movie, same timestamps. Direct 3840 x 1600 gate, no resampling or alignment, BT.709 to display BGR then OpenCV grayscale. Mean of shot metrics, NOT the whole timeline. Blind pairs use fixed 680 x 358 pixel windows without scaling.',means=means,shots=result),indent=2))
    print('FULL_SIZE',len(result),means,len(record),round(time.time()-start,2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='reference':reference()
    else:test(sys.argv[1])
