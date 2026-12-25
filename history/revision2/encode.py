"""Native Blender print from the rendered image sequence (never the reference movie)."""
import argparse,bpy,sys,struct,time
from pathlib import Path
base=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--frames',type=int,default=3577)
p.add_argument('--start',type=int,default=1)
p.add_argument('--source',default='production/Frames')
p.add_argument('--out',default='delivery/Spider-Man_vs_Hulk_Blender_4K.mp4')
p.add_argument('--quality',default='PERC_LOSSLESS')
p.add_argument('--preset',default='GOOD')
p.add_argument('--codec',default='H264')
p.add_argument('--container',default='MPEG4')
p.add_argument('--size',type=int,nargs=2,default=[3840,2160])
p.add_argument('--fps',type=int,default=24)
p.add_argument('--base',type=float,default=1.001)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
frames=[base/a.source/f'{k:04d}.png' for k in range(a.start,a.start+a.frames)]
for src in frames:
    with src.open('rb') as f:
        head=f.read(24);f.seek(-12,2)
        assert head[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',head[16:])==tuple(a.size) and f.read(12)[4:8]==b'IEND',src
dest=base/a.out;dest.parent.mkdir(exist_ok=True,parents=True)
tmp=dest.with_suffix('.writing'+dest.suffix)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='THE PRINT   /   UHD'
r=s.render
s.frame_start=1;s.frame_end=len(frames)
r.resolution_x,r.resolution_y=a.size
r.resolution_percentage=100;r.fps=a.fps;r.fps_base=a.base
r.use_compositing=False;r.use_sequencer=True;r.use_stamp=False
r.dither_intensity=0
s.view_settings.view_transform='Standard';s.view_settings.look='None'
s.view_settings.exposure=0;s.view_settings.gamma=1
s.sequencer_colorspace_settings.name='sRGB'
seq=s.sequence_editor_create()
strip=seq.strips.new_image(name='Cycles    /    RGB frames',filepath=str(frames[0]),channel=1,frame_start=1)
for frame in frames[1:]:strip.elements.append(frame.name)
strip.frame_final_duration=len(frames)
strip.colorspace_settings.name='sRGB'
strip.blend_type='REPLACE'
# Preserve original pixels in scope-angle renders. A change of gate, not a fit or crop.
assert a.size[0]==3840 and 1604<=a.size[1]<=2160
r.resolution_x=3840;r.resolution_y=2160
strip.transform.scale_x=strip.transform.scale_y=1.
strip.transform.offset_x=strip.transform.offset_y=0.
assert len(strip.elements)==a.frames and strip.frame_final_end==a.frames+1
s.frame_set(1);r.image_settings.file_format='FFMPEG';r.image_settings.color_mode='RGB'
ff=r.ffmpeg;ff.format=a.container;ff.codec=a.codec;ff.audio_codec='NONE'
ff.constant_rate_factor=a.quality;ff.ffmpeg_preset=a.preset;ff.gopsize=24;ff.use_autosplit=False
r.use_file_extension=False;r.filepath=str(tmp)
t=time.monotonic()
bpy.ops.render.render(animation=True)
assert tmp.exists() and tmp.stat().st_size>1024
tmp.replace(dest)
print('PRINTED',dest,a.frames,(3840,2160),'fps',a.fps/a.base,'seconds',round(time.monotonic()-t,2))
