"""Native linked-scene conform. 34 linked physical stages and two sample-synchronous Sound stem prints.
Blender 4.5 LTS --background --factory-startup -P code/assembly.py --
"""
import bpy,sys,os,json,time,hashlib,argparse,resource
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'code'))
from isolation import trees
from filmstock import pieces,lens,readtrim
CASES=json.load(open('code/cases.json'))
TAKES=json.load(open('code/cut.json'))
SHOTS=json.load(open('analysis/shots.json'))[:69]
PARENT={v:k for k,c in CASES.items() for v in c['clips']}
ap=argparse.ArgumentParser();ap.add_argument('--name',default='Spider_Man_vs_Hulk')
ap.add_argument('--timing',default='Press');ap.add_argument('--selection',nargs='+');ap.add_argument('--check',action='store_true');ap.add_argument('--render',type=int,nargs='+')
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
TRIMS=readtrim(a.timing);TAKES=pieces(TAKES)
RECORDS=json.load(open('critique/'+a.timing+'/Prints.json'))['stages']
if a.selection:
    CASES={k:c for k,c in CASES.items() if k in a.selection}
    TAKES=[d for d in TAKES if PARENT[d['name']] in CASES]
DISPLAYS=json.load(open('critique/DisplayMap.json'))
def needs(n):return DISPLAYS[n]['view']!='Standard'
def displaycoat(strip,n):
    if not needs(n):return
    d=DISPLAYS[n];strip.use_linear_modifiers=False;strip.use_float=True
    mod=strip.modifiers.new('Camera view  /  '+d['view']+'  /  '+('%+.2f'%d['exposure'])+' EV','CURVES')
    m=mod.curve_mapping;m.initialize();m.use_clip=False
    m.clip_max_x=float(d['x'][-1]);m.clip_max_y=1.
    for i in range(3):
        line=m.curves[i]
        line.points[0].location=(0.,0.);line.points[-1].location=(float(d['x'][-1]),1.)
        for x,y in zip(d['x'][1:-1],d['rgb'][i][1:-1]):line.points.new(float(x),float(y))
        for p in line.points:p.handle_type='VECTOR'
    m.update()

out=ROOT/'delivery'/(a.name+'.blend');out.parent.mkdir(exist_ok=True)
t0=time.monotonic()
def trace(*msg):print('CONFORM',round(time.monotonic()-t0,1),*msg,flush=True)
def keep():
    bpy.context.preferences.filepaths.save_version=0
def relative(lib):
    return bpy.path.abspath(lib.filepath)
def audit():
    s=bpy.context.scene
    assert s.get('Role')=='Native assembly',s.name
    strips=sorted([e for e in s.sequence_editor.strips if e.type=='SCENE'],key=lambda z:z.frame_final_start)
    sounds=sorted([e for e in s.sequence_editor.strips if e.type=='SOUND'],key=lambda z:z.channel)
    assert len(sounds)==len(bpy.data.sounds)==2
    assert len(strips)+2==len(s.sequence_editor.strips)
    stems=[]
    for st,name in zip(sounds,['Score_print.wav','Effects_print.wav']):
        snd=st.sound
        assert snd.filepath=='//../audio/'+name and not st.mute and not st.modifiers and st.volume==1.,snd.filepath
        file=Path(bpy.path.abspath(snd.filepath)).resolve()
        assert file==ROOT/'audio'/name and file.is_file()
        assert (st.frame_final_start,st.frame_final_end)==(1,3578),(name,st.frame_final_start,st.frame_final_end)
        stems.append(dict(path=str(file.relative_to(ROOT)),track=st.channel,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),samples=7161154))
    assert {item['track'] for item in stems}=={3,4}
    assert len(strips)==len(TAKES) and len(bpy.data.libraries)==len(CASES)
    assert not [o for o in bpy.data.objects if o.is_missing]
    rows=[];libs={}
    for b in bpy.data.libraries:
        assert b.filepath.startswith('//'),b.filepath
        p=Path(relative(b)).resolve()
        assert p.is_file() and p.parent==ROOT/'studio/Stages',str(p)
        n=p.stem;sha=hashlib.sha256(p.read_bytes()).hexdigest()
        assert sha==RECORDS[n]['sha256'],n
        libs[n]=dict(path=str(p.relative_to(ROOT)),sha256=sha,bytes=p.stat().st_size)
    cursor=1
    for strip,meta in zip(strips,TAKES):
        assert strip.type=='SCENE' and strip.scene and not strip.scene.is_missing
        assert all(mod.type=='CURVES' and not mod.input_mask_id and not mod.input_mask_strip for mod in strip.modifiers)
        if meta['shot'] in range(1,70) and str(meta['shot']) in TRIMS:assert len(strip.modifiers)==1+int(needs(PARENT[meta['name']]))
        scene=strip.scene;n=PARENT[meta['name']];start=meta['first'];end=meta['last']
        assert scene['Take ID']==n and scene.library and scene.camera and scene.render.engine=='CYCLES'
        assert scene.render.resolution_x==3840 and scene.render.resolution_y in [1600,1604,1608,2160]
        assert strip.frame_final_start==start and strip.frame_final_end==end+1
        if not a.selection:assert cursor==start
        assert (scene.frame_start+start-strip.frame_start)==start and scene.frame_end>=end
        assert not scene.render.use_sequencer and not strip.mute and strip.transform.scale_x==1. and strip.transform.scale_y==1.
        rows.append(dict(stage=n,strip=strip.name,shot=meta['shot'],rgb_curves=len(strip.modifiers),frame_in=start,frame_out=end,gate=scene.render.resolution_y))
        cursor=end+1
    assert (a.selection or cursor==3454) and s.frame_end==3577 and s.frame_start==1
    banned=[(owner.name,n.name) for g,owner in trees() for n in g.nodes if n.type in {'IMAGE','TEX_IMAGE','TEX_ENVIRONMENT','MOVIECLIP','TEX_IES'}]
    bad={'raster_nodes':banned,'images':[im.name for im in bpy.data.images if im.source!='VIEWER'],
         'movie_clips':len(bpy.data.movieclips),'unexpected_sounds':len(bpy.data.sounds)-2,
         'unexpected_strips':[st.name for sc in bpy.data.scenes if sc.sequence_editor for st in sc.sequence_editor.strips if st.type!='SCENE' and not (sc==s and st.type=='SOUND')],
         'uv_projection':[ob.name for ob in bpy.data.objects for m in ob.modifiers if m.type=='UV_PROJECT']}
    assert not any(bad.values()),bad
    metrics={'objects':len(bpy.data.objects),'cameras':len(bpy.data.cameras),'meshes':len(bpy.data.meshes),'vertices':sum(len(m.vertices) for m in bpy.data.meshes),
             'rigs':len(bpy.data.armatures),'bones':sum(len(q.bones) for q in bpy.data.armatures),'lights':len(bpy.data.lights),'actions':len(bpy.data.actions)}
    report=dict(blender=bpy.app.version_string,stems=stems,stages=libs,conform=rows,excluded=bad,stats=metrics,gate=[3840,2160],rate=[24000,1001],
              action_frames=3453,black_tail=124,frames=3577,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),master=out.name,
              peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    Path('critique',a.name+'_audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    trace('VERIFIED',len(libs),'files',len(rows),'scene strips',metrics,'MB',report['peak_rss_mb'])
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True);keep()
    s=bpy.context.scene;s.name='00   /   Spider-Man vs Hulk     •     Native 3D'
    s['Role']='Native assembly';s['Edit']='Open the stage in studio/Stages to edit the original geometry, animation, lenses and lighting.'
    s['Clock']='1–3453  /  69 shots     •     3454–3577  /  black hold     •     24000/1001'
    s.frame_start=1;s.frame_end=3577
    r=s.render;r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100
    r.engine='CYCLES';s.cycles.device='GPU';r.fps=24;r.fps_base=1.001;r.use_sequencer=True;r.use_compositing=False
    r.use_stamp=False;r.film_transparent=False;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
    r.filepath='//Frames/';s.view_settings.view_transform='Standard';s.view_settings.look='None';s.sequencer_colorspace_settings.name='sRGB'
    sce=s.sequence_editor_create();stages={}
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    for n,entry in CASES.items():
        fn=ROOT/'studio/Stages'/(n+'.blend');rec=RECORDS[n]
        assert fn.stat().st_size==rec['bytes']
        key=rec['scene']
        with bpy.data.libraries.load(str(fn),link=True,relative=True) as (src,dst):
            assert key in src.scenes,(fn,key,src.scenes)
            dst.scenes=[key]
        sc=dst.scenes[0]
        assert sc['Take ID']==n and not sc.is_missing and sc.camera,n
        sc.library.filepath='//../studio/Stages/'+fn.name
        stages[n]=sc;trace(n,sc.frame_start,sc.frame_end)
    for i,t in enumerate(TAKES):
        n=PARENT[t['name']];sc=stages[n];f=t['first'];last=t['last']
        label='%02d    /    %s    •    %04d – %04d'%(i+1,n,f,last)
        strip=sce.strips.new_scene(label,sc,channel=1+(i%2),frame_start=sc.frame_start)
        strip.frame_offset_start=f-sc.frame_start;strip.frame_offset_end=sc.frame_end-last
        if hasattr(strip,'scene_input'):strip.scene_input='CAMERA'
        strip.transform.scale_x=strip.transform.scale_y=1.;strip.transform.offset_x=strip.transform.offset_y=0.
        strip.blend_type='REPLACE';strip.color_tag='COLOR_%02d'%(1+list(CASES).index(n)%9)
        displaycoat(strip,n)
        lens(strip,sc.render.resolution_y,TRIMS.get(str(t['shot'])))
        strip.select=False
        assert (strip.frame_final_start,strip.frame_final_end)==(f,last+1),(label,strip.frame_final_start,strip.frame_final_end)
    for ch,label,file in [(3,'M   /   Against the Glass • Sound original score','Score_print.wav'),(4,'FX  /   contact, air and space • Sound','Effects_print.wav')]:
        path=ROOT/'audio'/file
        assert path.exists()
        strip=sce.strips.new_sound(label,str(path),channel=ch,frame_start=1)
        strip.sound.filepath='//../audio/'+file
        if hasattr(strip,'show_waveform'):strip.show_waveform=True
        strip.select=False;strip.volume=1.
        strip.color_tag='COLOR_06' if ch==3 else 'COLOR_03'
        assert abs(strip.frame_final_duration-3577)<=1,strip.frame_final_duration
        strip.frame_final_duration=3577
        trace('MIX',file,strip.frame_final_duration,strip.channel)
    for channel,label in [(1,'A   ·   CAMERAS'),(2,'B   ·   CAMERAS'),(3,'M   ·   SCORE'),(4,'FX  ·   SOUND DESIGN')]:
        if channel<len(sce.channels):sce.channels[channel].name=label
    s['Mix']='Against the Glass   /   48 kHz   ·   Volume 1.0 on channels 3 + 4 recreates full mix.'
    s['Revision']='03   /   Native camera negative   /   4.5.9'
    for shot in SHOTS:s.timeline_markers.new('%02d   /   %s'%(shot['id'],shot['title']),frame=shot['start'])
    s.timeline_markers.new('70   /   Black tail',frame=3454)
    text=bpy.data.texts.new('START HERE   •   Native edit')
    text.write('SPIDER-MAN vs HULK     /     NATIVE 3D\n\nLinked camera strips from 34 physical stages. There are no movie strips.\nEdit a stage directly under studio/Stages. Save it and reopen this master.\nChannels 3 and 4 are the original Sound score and effects. Keep audio and studio beside delivery.\nFor playback open Spider_Man_vs_Hulk_4K.mp4. The 3D edit does not need that file.\n\n')
    for t in TAKES:text.write('%04d – %04d     %s.blend\n'%(t['first'],t['last'],PARENT[t['name']]))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.type='SEQUENCE_EDITOR';v=area.spaces.active;v.view_type='SEQUENCER';v.show_region_ui=False
    s.frame_set(1);bpy.context.window.scene=s
    for area in bpy.context.screen.areas:
        if area.type=='SEQUENCE_EDITOR':
            region=next((r for r in area.regions if r.type=='WINDOW'),None)
            if region:
                with bpy.context.temp_override(area=area,region=region):
                    if bpy.ops.sequencer.view_all.poll():bpy.ops.sequencer.view_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    trace('SAVED',out.name,out.stat().st_size)
if not a.check:build()
bpy.ops.wm.open_mainfile(filepath=str(out),load_ui=False,use_scripts=False);keep();audit()
if a.render:
    s=bpy.context.scene
    pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
    for dev in pref.devices:dev.use=(dev.type=='OPTIX')
    assert any(dev.use for dev in pref.devices)
    target=ROOT/'critique'/'NativeWitness';target.mkdir(exist_ok=True)
    for frame in a.render:
        s.frame_set(frame);s.render.filepath=str(target/('%04d.png'%frame))
        trace('WITNESS',frame);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        assert Path(s.render.filepath).stat().st_size>1100
        trace('RENDER_OK',frame)
