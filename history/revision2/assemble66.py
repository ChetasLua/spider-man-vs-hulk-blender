"""No transcoding. Change out just the Blender-encoded IDR range from 3132 through 3187.
Require H.264 sample continuity, the original total duration, and exact agreement of decoded frames."""
from measure import *
import verification as V
import concurrent.futures as cf
base=Path('delivery/Native_Remaster_4K.mp4')
ins=Path('delivery/Shot_66_Performance_4K.mp4')
target=Path('delivery/Performance_Cut_4K.mp4')
tmp=Path('/tmp/s66mux.mp4')
d=Path('critique/Alternates')
def clock(n,ticks=0.):return '%.6f'%((n*1001+ticks)/24000)
V.TOTAL=56;data=V.inspect_mp4(ins);V.TOTAL=3577
assert data['exact_rate']
print('INSERT',data,flush=True)
def submit(offset):
    ll=Path('/tmp/roll66.ffconcat')
    ll.write_text('ffconcat version 1.0\nfile %s\noutpoint %s\nduration %s\nfile %s\nduration %s\nfile %s\ninpoint %s\nduration %s\n'%(base.resolve(),clock(3131,-.2),clock(3131),ins.resolve(),clock(56),base.resolve(),clock(3187,offset),clock(390)))
    subprocess.run([FF,'-y','-nostdin','-loglevel','error','-f','concat','-safe','0','-i',str(ll),'-map','0:v:0','-c:v','copy','-an','-video_track_timescale','24000',str(tmp)],check=True)
    return V.inspect_mp4(tmp)
for off in (.27,0.,-.23):
    try:
        t=submit(off)
        if t['exact_rate'] and t['max_pts_error_ticks']==0.:break
    except ValueError as e:print('clock retry',off,e,flush=True)
else:raise ValueError('mux failed timing check')
print('CONTAINER_OK',t,flush=True)
def checks(path):
    out=subprocess.run([FF,'-nostdin','-v','error','-xerror','-threads','7','-i',str(path),'-map','0:v:0','-pix_fmt','yuv420p','-threads','3','-fps_mode','passthrough','-f','framehash','-hash','sha256','-'],check=True,stdout=subprocess.PIPE).stdout.decode()
    vals=[u.split(',')[-1].strip() for u in out.splitlines() if u and u[0]!='#']
    assert all(len(u)==64 for u in vals)
    print('DECODED',path.name,len(vals),flush=True)
    return vals
def test():
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        old,small,new=list(pool.map(checks,[base,ins,tmp]))
    assert [len(old),len(small),len(new)]==[3577,56,3577]
    expect=old[:3131]+small+old[3187:]
    wrong=[i+1 for i,(u,v) in enumerate(zip(new,expect)) if u!=v]
    print('MISMATCH',len(wrong),wrong[:6],flush=True)
    assert not wrong
    dfl=[i+1 for i,(u,v) in enumerate(zip(old,new)) if u!=v]
    assert dfl==list(range(3132,3188)),dfl
    rec={'decode':'SHA-256 of every decoded UHD YUV420p picture, compared against the two full-resolution Blender prints.',
         'equal_to_original_blender_cut':3521,'equal_to_separate_pickup':56,'mismatched_frames':wrong,
         'changed_range_inclusive':[3132,3187],'first_cut_sha256':digest(base),'insert_sha256':digest(ins),
         'movie_sha256':digest(tmp),'movie':t,'shot':data,'method':'No transcoding. Concatenate native Blender H264 packets at two IDR cuts. Rewrap container only.'}
    (d/'Conform66.json').write_text(json.dumps(rec,indent=2))
    (d/'Conform66.sha256').write_text(''.join('%04d  %s\n'%(i+1,h) for i,h in enumerate(new)))
    shutil.copyfile(tmp,target.with_suffix('.writing'))
    assert digest(target.with_suffix('.writing'))==rec['movie_sha256']
    target.with_suffix('.writing').replace(target)
    print('SWAP_OK',target,rec['movie_sha256'],flush=True)
test()
