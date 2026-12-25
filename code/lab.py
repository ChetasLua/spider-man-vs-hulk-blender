"""Blender 4.5 LTS: single-purpose native stage builder and paired radiometric probes.
Usage --mode build, proof or final. Inputs are studio .blend files plus numerical
performance measurements. The final release is re-opened with all raster nodes forbidden.
"""
from pathlib import Path
import sys,bpy,numpy as np,time,math,os,json,argparse,traceback,hashlib,struct,re
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'code'));sys.dont_write_bytecode=True
from isolation import isolate,audit
CASES=json.loads(Path('code/cases.json').read_text())
SHOTS=json.loads(Path('analysis/shots.json').read_text())[:69]
def blocks(c):
    return [(q['id'],max(c['start'],q['start']),min(c['end'],q['end']),q['hero']) for q in SHOTS if q['end']>=c['start'] and q['start']<=c['end'] and not(c['take']=='Aftershock' and q['id']==60)]
def select(c,kind):
    values=[]
    for num,a,b,h in blocks(c):
        h=int(h if a<=h<=b else (a+b)//2)
        pts=([h] if kind=='single' else [h,a+int((b-a)*.13),a+int((b-a)*.83)])
        if b-a>=82 and kind!='single':pts+=[a+int((b-a)*.43),a+int((b-a)*.65)]
        if kind=='dense' and b-a>23:pts+=[a+2,b-2,(a+b)//2]
        if kind=='check':pts=[h,a+(b-a)*1//3,a+(b-a)*2//3]
        values.extend(pts)
    return sorted(set(values))
def atomic(file,data):
    file=Path(file);file.parent.mkdir(exist_ok=True,parents=True)
    temp=file.with_suffix('.tmp.'+str(os.getpid()));temp.write_text(json.dumps(data,indent=1,ensure_ascii=False,default=lambda v:v.item() if hasattr(v,'item') else str(v)))
    temp.replace(file)
def openfile(path,prefix=''):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    s=next(v for v in bpy.data.scenes if v.name.startswith(prefix)) if prefix else bpy.context.scene
    bpy.context.window.scene=s;return s
def lampconfig(s,quality,threads,pct,probes=False):
    r=s.render;c=s.cycles;r.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices();hard=[]
    for d in prefs.devices:
        d.use=d.type=='OPTIX'
        if d.use:hard.append(d.name)
    assert hard,'No OptiX GPU; CPU fallback is disabled'
    r.threads_mode='FIXED';r.threads=threads
    c.device='GPU';c.samples=quality;c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=True;c.denoising_prefilter='FAST';c.denoising_quality='BALANCED'
    c.use_denoising=True;c.use_auto_tile=False;c.use_adaptive_sampling=quality>10
    c.max_bounces=min(max(2,c.max_bounces),3);c.glossy_bounces=min(2,c.glossy_bounces);c.diffuse_bounces=1
    if s.name.startswith(('67','69')):c.max_bounces=max(5,c.max_bounces);c.glossy_bounces=3
    r.use_sequencer=False;r.use_persistent_data=True;r.resolution_percentage=pct
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=1
    r.use_file_extension=True;r.use_stamp=False
    if hasattr(r,'compositor_device'):r.compositor_device='GPU'
    if probes:
        r.use_motion_blur=False
        if hasattr(r,'compositor_precision'):r.compositor_precision='FULL'
    return hard
def publish(s,c,out):
    out.parent.mkdir(exist_ok=True,parents=True)
    s.frame_set(select(c,'single')[0]);bpy.context.view_layer.update()
    s.render.filepath='//../Frames/'+c['take']+'/';s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.fps=24;s.render.fps_base=1.001;s.render.use_sequencer=False
    s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=32;s.cycles.use_denoising=True
    s['Release']='Native stage 03 / no photographic textures, no video inputs'
    s['Take ID']=c['take'];s['First frame']=c['start'];s['Last frame']=c['end']
    d=bpy.data.texts.get('READ ME') or bpy.data.texts.new('READ ME');d.clear()
    d.write('SPIDER-MAN vs HULK     /     '+c['take'].upper()+'\n\nPhysical 3D reconstruction. No plate, image texture, image sequence or movie input. The source is a measurement and review reference only.\n\n')
    d.write('The scene is self-contained. Geometry, sculpt keys, lamps and motion are native to this file. Use Numpad 0 and F12. The 3D camera, lights and poses are editable; the final viewing print has a 3840 x 2160 frame and a 3840 x 1600 visible gate. Coordinates outside the measured view are inferred.\n\n')
    d.write('\n'.join('%02d   /   %04d – %04d    %s'%(i,a,b,SHOTS[i-1]['title']) for i,a,b,h in blocks(c)))
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.shading.type='SOLID';v.shading.color_type='MATERIAL'
    temp=out.with_suffix('.building.blend')
    result=bpy.ops.wm.save_as_mainfile(filepath=str(temp.resolve()),relative_remap=True,compress=True)
    assert 'FINISHED' in result and temp.is_file()
    temp.replace(out)
def loadmods(s,c,modules):
    logs={}
    import importlib
    for key in modules:
        if not key:continue
        stamp=time.monotonic()
        q=importlib.import_module(key)
        bpy.context.window.scene=s
        logs[key]=q.apply(s,c);bpy.context.view_layer.update()
        print('APPLIED',key,c['take'],round(time.monotonic()-stamp,2),flush=True)
    return logs
def physical(s,c):
    i=c['take']
    # All cuts take ordinary finite shutters. Preserve deliberately keyed instantaneous cuts.
    r=s.render
    if not (s.animation_data and s.animation_data.action and any('shutter' in f.data_path for f in s.animation_data.action.fcurves)):
        r.use_motion_blur=True
        r.motion_blur_shutter={'Window':.34,'FirstStrike':.328,'Corridor':.276,'Lattice':.307,'Breakout':.27,'Snarl':.298,'Glance':.32,'Resolve':.255,'Breach':.34,'Rush':.345,'Collision':.33,'Burst':.291,'Gravity':.301,'Inversion':.31,'Pressure':.325,'Mask':.268}.get(i,max(.247,min(.355,r.motion_blur_shutter)))
    r.use_sequencer=False;r.use_stamp=False
    r.resolution_percentage=100;r.fps=24;r.fps_base=1.001
    assert r.resolution_x==3840 and r.resolution_y in (1600,1604,1608,2160),(i,r.resolution_x,r.resolution_y)
    # Deliberately restore directional falloff to the physical window and portrait units.
    if i in ('Snarl','Resolve'):
        for o in s.objects:
            if o.type!='LIGHT' or o.data.type!='AREA':continue
            if 'fill' in o.name.lower():o.data.energy*=.85
            o.data.specular_factor=min(o.data.specular_factor,1.)
    s.cycles.sample_clamp_indirect=3.2
    if s.cycles.transparent_max_bounces<5:s.cycles.transparent_max_bounces=6
def group_lamps(s,c,dest):
    # Keep membership constant per stage; never touch the shot file after the dry save.
    all_lamp={}
    for obj in s.objects:
        if obj.type=='LIGHT':all_lamp.setdefault(obj.data.name,[]).append(obj)
    used=sorted(all_lamp,key=lambda n:-max(o.data.energy for o in all_lamp[n]))
    groups={}
    for k,n in enumerate(used):
        obj=all_lamp[n][0]
        if k<9:idx=k
        else:
            label=n.casefold()
            idx=9+int(any(t in label for t in ['edge','rim','rear','sky','sun','strip','blue','glass','window','east','cool']))
        g='R%02d'%idx;groups.setdefault(g,[]).append(n)
    vl=s.view_layers[0]
    for key,names in groups.items():
        if not vl.lightgroups.get(key):vl.lightgroups.add(name=key)
        for name in names:
            for o in all_lamp[name]:o.lightgroup=key
    if s.world:
        vl.lightgroups.add(name='Rsky');s.world.lightgroup='Rsky'
        groups['Rsky']=['_world_']
    contains=s.use_nodes
    s.use_nodes=True;tree=s.node_tree
    if not contains:
        # The default compositor already connects Render Layers to Composite on creation.
        if not any(n.type=='COMPOSITE' for n in tree.nodes):
            p=tree.nodes.new('CompositorNodeRLayers');f=tree.nodes.new('CompositorNodeComposite')
            tree.links.new(p.outputs['Image'],f.inputs['Image'])
    s.render.use_compositing=True
    layer=tree.nodes.new('CompositorNodeRLayers')
    layer.layer=vl.name
    bpy.context.view_layer.update()
    slots=['Image']+['Combined_'+key for key in groups]
    save=tree.nodes.new('CompositorNodeOutputFile');save.base_path=str(dest.resolve());save.format.file_format='OPEN_EXR';save.format.color_depth='16';save.format.color_mode='RGBA';save.format.exr_codec='ZIP'
    save.file_slots.clear()
    for name in slots:
        if layer.outputs.get(name) is None:raise RuntimeError((name,[v.name for v in layer.outputs]))
        port=save.file_slots.new(name+'-');tree.links.new(layer.outputs[name],port)
    return groups,slots
def readlayers(dest,frame,slots):
    data=[]
    for key in slots:
        fn=dest/('%s-%04d.exr'%(key,frame))
        im=bpy.data.images.load(str(fn.resolve()),check_existing=False)
        w,h=im.size;pix=np.empty(w*h*4,dtype='f');im.pixels.foreach_get(pix);bpy.data.images.remove(im)
        img=pix.reshape(h,w,4)[::-1,:,:3];hh=min(h,round(w*1600/3840));t=(h-hh)//2
        img=img[t:t+hh]
        # 96 x 40 incident-radiance readings, never images from the target.
        x=np.rint(np.linspace(0,w,97)).astype(np.int32)
        y=np.rint(np.linspace(0,hh,41)).astype(np.int32)
        field=np.add.reduceat(np.add.reduceat(img,x[:-1],axis=1),y[:-1],axis=0)/(np.diff(y)[:,None,None]*np.diff(x)[None,:,None])
        data.append(np.clip(np.nan_to_num(field),0,1000).astype('f'))
        fn.unlink()
    np.save(dest/('flux%04d.npy'%frame),np.stack(data).astype('float16'))
def meter(s,c,frames,dest,groups=True):
    dest.mkdir(parents=True,exist_ok=True);lights,slots=group_lamps(s,c,dest) if groups else ({},[])
    readings=[]
    for f in frames:
        start=time.monotonic();s.frame_set(f);bpy.context.view_layer.update()
        name=dest/('%04d.png'%f);s.render.filepath=str(name.resolve())
        result=bpy.ops.render.render(scene=s.name,write_still=True)
        assert 'FINISHED' in result and name.is_file()
        if slots:readlayers(dest,f,slots)
        rec=dict(frame=f,camera=s.camera.name,lens=round(s.camera.data.lens,3),shift=[s.camera.data.shift_x,s.camera.data.shift_y],height=s.render.resolution_y,energy={k:bpy.data.lights[k].energy for group in lights.values() for k in group if k!='_world_'},seconds=round(time.monotonic()-start,2))
        readings.append(rec);print('METER',c['take'],f,rec['seconds'],flush=True)
    atomic(dest/'measures.json',dict(groups=lights,read=readings,aperture=[s.render.resolution_x,s.render.resolution_y],view=s.view_settings.view_transform,exposure=s.view_settings.exposure))
def perform(args,who):
    c=CASES[who].copy();c.update(root=str(ROOT),classic_mask=args.classic_mask)
    stamp=time.monotonic()
    case=Path(c['project'])
    basic=Path('work/clean')/(who+'.blend')
    final=Path('studio/Remaster')/(who+'.blend')
    log=Path('critique/Build')/(who+'.json')
    dest=Path('work/probes')/who
    if args.mode in ('build','clean','inspect','develop'):
        s=openfile(case,c['selection'])
        rep=dict(context=c,original=s.name,original_gate=[s.render.resolution_x,s.render.resolution_y],start=s.frame_start,end=s.frame_end,
                 saved_images=[(v.name,list(v.size)) for v in bpy.data.images],objects=len(s.objects))
        if args.mode=='inspect':
            rep.update(libraries=[v.filepath for v in bpy.data.libraries],
                       scenes=[(v.name,v.frame_start,v.frame_end) for v in bpy.data.scenes],lamps=[o.name for o in s.objects if o.type=='LIGHT'],actors=[(o.name,len(o.pose.bones)) for o in s.objects if o.type=='ARMATURE'])
            atomic(Path('critique/Incoming')/(who+'.json'),rep);print('INSPECTED',who,rep['original'],rep['start'],rep['end'],len(rep['saved_images']),flush=True);return
        assert s.frame_start<=c['start'] and c['end']<=s.frame_end,(who,s.name,c,s.frame_start,s.frame_end)
        rep['clean']=isolate(s)
        rep['pre']=audit(s);physical(s,c)
        if args.mode!='clean':
            rep['changes']=loadmods(s,c,args.modules.split(','))
        rep['geometry']=audit(s)
        rep['seconds']=round(time.monotonic()-stamp,2)
        atomic(log,rep)
        publish(s,c,basic)
        print('CLEAN',who,rep['geometry']['vertices'],rep['seconds'],flush=True)
        if args.mode=='clean':return
    if args.mode in ('build','meter','develop'):
        s=openfile(basic)
        audit(s)
        lampconfig(s,args.samples,args.threads,args.scale,True)
        frames=args.frames or select(c,args.kind)
        meter(s,c,frames,dest,not args.simple)
        print('MEASURED',who,frames,flush=True)
        if args.mode!='develop':return
    if args.mode in ('final','develop'):
        from cues import install
        s=openfile(basic)
        audit(s)
        result=install(s,c)
        rep=json.loads(log.read_text());rep['relight']=result
        publish(s,c,final)
        s=openfile(final);rep['reopen']=audit(s);rep['file']=str(final)
        rep['bytes']=final.stat().st_size;rep['sha256']=hashlib.sha256(final.read_bytes()).hexdigest()
        atomic(log,rep)
        print('PUBLISHED',who,rep['bytes'],flush=True)
        if not args.show:return
    if args.mode in ('proof','final','develop'):
        s=openfile(final);audit(s)
        lampconfig(s,args.samples,args.threads,args.scale,False)
        meter(s,c,args.frames or select(c,args.kind),Path('critique/Approval')/who,False)
        print('PROOF',who,flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mode',choices=['inspect','clean','build','meter','develop','final','proof'],required=True)
    p.add_argument('--take',nargs='+',default=list(CASES))
    p.add_argument('--frames',nargs='+',type=int);p.add_argument('--threads',type=int,default=9)
    p.add_argument('--kind',default='std',choices=['single','std','dense','check'])
    p.add_argument('--samples',type=int,default=8);p.add_argument('--scale',type=int,default=15)
    p.add_argument('--modules',default='movement,anatomy_hulk,anatomy_spider')
    p.add_argument('--classic-mask',action='store_true');p.add_argument('--simple',action='store_true')
    p.add_argument('--show',action='store_true');p.add_argument('--deadline',type=int,default=0)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    failed=[]
    for key in a.take:
        if a.deadline and time.time()>a.deadline:break
        print('UNIT',a.mode,key,flush=True)
        try:perform(a,key)
        except Exception as e:
            traceback.print_exc()
            print('ISSUE',key,str(e)[:500],flush=True);failed.append(key)
    print('LAB_RETURN',a.mode,'errors',failed,flush=True)
    if failed:raise RuntimeError(str(failed))
if __name__=='__main__':main()
