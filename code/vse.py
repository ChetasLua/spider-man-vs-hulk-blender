"""Blender digital intermediate / only freshly rendered negatives output by the audited CG stages.
The video output of this tool is a viewing copy, not the linked native editorial master.
"""
from pathlib import Path
import bpy,sys,os,time,json,hashlib,argparse,shutil,re
root=Path(__file__).resolve().parents[1];os.chdir(root);sys.path.insert(0,str(root/'code'))
from filmstock import pieces,lens,readtrim
arg=argparse.ArgumentParser()
arg.add_argument('--label',default='Press');arg.add_argument('--pilot',nargs='+',type=int)
arg.add_argument('--out',default='PictureLock')
arg.add_argument('--limit',type=int,default=0)
arg.add_argument('--dry',action='store_true')
arg.add_argument('--cache',default='work/prints')
arg.add_argument('--quality',default='PERC_LOSSLESS')
arg.add_argument('--preset',default='REALTIME')
a=arg.parse_args(sys.argv[sys.argv.index('--')+1:])
term=Path('critique')/a.label;curves=readtrim(a.label)
listings=json.load(open(term/'Prints.json'));takes=pieces(listings['clips'])
if not a.pilot and not a.limit:
    assert listings['active_frames']==3453 and len(curves)==69
    assert takes[0]['first']==1 and takes[-1]['last']==3453
    assert all(x['last']+1==y['first'] for x,y in zip(takes,takes[1:]))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;r=s.render;r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100
r.threads_mode='FIXED';r.threads=12;r.use_sequencer=True;r.use_compositing=False;r.dither_intensity=0;r.use_stamp=False
r.fps=24;r.fps_base=1.001
s.frame_start=1;s.frame_end=a.limit or 3577
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0.
s.sequencer_colorspace_settings.name='sRGB';r.use_file_extension=False
seq=s.sequence_editor_create();start=time.monotonic()
temp=Path('/tmp')/('developed_'+a.label);temp.mkdir(exist_ok=True)
for i,t in enumerate(takes):
    x=t['first'];last=t['last']
    if a.pilot and not any(x<=n<=last for n in a.pilot):continue
    if a.limit and x>a.limit:continue
    assert re.fullmatch(r'[A-Za-z0-9]+_\d+_\d+(R\d+)?',t['name'])
    label='S%02d   /   '%t['shot']+t['name']
    folder=Path(a.cache)/t['name'];fn=folder/('%04d.png'%x)
    assert fn.is_file() and not fn.is_symlink(),fn
    st=seq.strips.new_image(label,str(fn.resolve()),channel=i%2+1,frame_start=x)
    for frame in range(x+1,last+1):
        file='%04d.png'%frame
        assert (folder/file).is_file() and not (folder/file).is_symlink()
        st.elements.append(file)
    st.frame_final_duration=last-x+1;st.colorspace_settings.name='sRGB'
    assert st.elements[0].orig_width==3840 and st.elements[0].orig_height in (1600,1604,1608,2160)
    assert (st.frame_final_start,st.frame_final_end)==(x,last+1),(x,last,st.frame_final_start,st.frame_final_end)
    lens(st,st.elements[0].orig_height,curves[str(t['shot'])])
    print('PREP',t['shot'],t['name'],x,last,flush=True)
assert all(q.type=='IMAGE' and not q.mute for q in seq.strips) and not bpy.data.movieclips
if a.pilot:
    d=term/'LensTests';d.mkdir(exist_ok=True)
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
    for f in a.pilot:
        if not any(t['first']<=f<=t['last'] for t in takes):continue
        s.frame_set(f);r.filepath=str((d/('%04d.png'%f)).resolve())
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        print('SAMPLE',f,flush=True)
elif not a.dry:
    s.frame_set(1);r.image_settings.file_format='FFMPEG';r.image_settings.color_mode='RGB';ff=r.ffmpeg
    ff.format='MPEG4';ff.codec='H264';ff.audio_codec='NONE';ff.ffmpeg_preset=a.preset;ff.constant_rate_factor=a.quality
    ff.gopsize=24;ff.use_autosplit=False
    dest=Path('work')/(a.out+'.mp4');target=dest.with_suffix('.partial.mp4')
    def printed(s,*unused):
        if s.frame_current%120==0:print('VSE',s.frame_current,round(time.monotonic()-start,2),flush=True)
    bpy.app.handlers.render_write.append(printed)
    r.filepath=str(target.resolve());assert 'FINISHED' in bpy.ops.render.render(animation=True)
    assert target.stat().st_size>10000
    target.replace(dest)
    print('NATIVE_MOVIE',dest,dest.stat().st_size,s.frame_end,round(time.monotonic()-start,3),flush=True)
print('LAB_FINISHED',round(time.monotonic()-start,3),flush=True)
