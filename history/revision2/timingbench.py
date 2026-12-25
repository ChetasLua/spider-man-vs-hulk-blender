"""Blender digital intermediate / only images or clips output by the audited CG stages.
The video output of this tool is a viewing copy, not the linked native editorial master.
"""
from pathlib import Path
import bpy,sys,os,time,json,hashlib,argparse,shutil
root=Path(__file__).resolve().parents[1];os.chdir(root);sys.path.insert(0,str(root/'code'))
from filmstock import pieces,lens,readtrim
arg=argparse.ArgumentParser()
arg.add_argument('--label',default='Negative');arg.add_argument('--pilot',nargs='+',type=int)
arg.add_argument('--out',default='Native_Remaster_4K')
arg.add_argument('--limit',type=int,default=0)
arg.add_argument('--dry',action='store_true')
arg.add_argument('--cache',default='')
arg.add_argument('--quality',default='PERC_LOSSLESS')
arg.add_argument('--preset',default='REALTIME')
a=arg.parse_args(sys.argv[sys.argv.index('--')+1:])
term=Path('critique')/a.label;curves=readtrim(a.label)
listings=json.load(open(term/'Prints.json'));takes=pieces(listings['clips'])
if a.limit==48 and a.cache and a.label=='Interim':
    takes=[dict(takes[0],last=48)]
else:
    assert listings['active_frames']==3453 and len(curves)==69
    assert takes[0]['first']==1 and takes[-1]['last']==3453
    assert all(x['last']+1==y['first'] for x,y in zip(takes,takes[1:]))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;r=s.render;r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100
r.use_sequencer=True;r.use_compositing=False;r.dither_intensity=0;r.use_stamp=False
r.fps=24;r.fps_base=1.001
s.frame_start=1;s.frame_end=a.limit or 3577
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0.
s.sequencer_colorspace_settings.name='sRGB';r.use_file_extension=False
seq=s.sequence_editor_create();start=time.monotonic()
temp=Path('/tmp')/('developed_'+a.label);temp.mkdir(exist_ok=True)
for i,t in enumerate(takes):
    x=t['first'];last=t['last']
    if a.pilot and not any(x<=n<=last for n in a.pilot):continue
    assert t['output']==t['name']+'.mp4' and '/' not in t['name']
    file=Path('delivery/Native')/t['output'];label='S%02d   /   '%t['shot']+t['name']
    if a.cache:
        folder=Path(a.cache)/t['name'];fn=folder/('%04d.png'%x)
        st=seq.strips.new_image(label,str(fn.resolve()),channel=i%2+1,frame_start=x)
        for frame in range(x+1,last+1):st.elements.append('%04d.png'%frame)
        st.frame_final_duration=last-x+1;st.colorspace_settings.name='sRGB'
        assert st.elements[0].orig_width==3840 and st.elements[0].orig_height in (1600,1604,1608,2160)
    else:
        dst=temp/t['output']
        if not dst.exists() or dst.stat().st_size!=t['bytes']:shutil.copyfile(file,dst)
        assert hashlib.sha256(dst.read_bytes()).hexdigest()==t['sha256']
        st=seq.strips.new_movie(label,str(dst),channel=i%2+1,frame_start=t['source_first'])
        assert st.frame_duration==t['count'] and st.elements[0].orig_width==3840 and st.elements[0].orig_height==2160,(label,st.frame_duration,t['count'])
        st.frame_offset_start=x-t['source_first'];st.frame_offset_end=t['source_last']-last;st.use_proxy=False
    assert (st.frame_final_start,st.frame_final_end)==(x,last+1),(x,last,st.frame_final_start,st.frame_final_end)
    lens(st,st.elements[0].orig_height,curves[str(t['shot'])])
    print('PREP',t['shot'],t['name'],x,last,flush=True)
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
    dest=Path('/tmp')/(a.out+'.mp4');target=dest.with_suffix('.partial.mp4')
    r.filepath=str(target.resolve());assert 'FINISHED' in bpy.ops.render.render(animation=True)
    assert target.stat().st_size>10000
    target.replace(dest)
    print('NATIVE_MOVIE',dest,dest.stat().st_size,s.frame_end,round(time.monotonic()-start,3),flush=True)
print('LAB_FINISHED',round(time.monotonic()-start,3),flush=True)
