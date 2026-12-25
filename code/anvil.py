import sys,os,bpy,json,time,math,re,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'code'));sys.dont_write_bytecode=True
from lab import openfile,lampconfig,loadmods,audit,atomic,CASES,blocks,select,SHOTS
from mathutils import Vector,Matrix,Quaternion,Euler
from collections import Counter
def seed(t):
    path=Path('../Fight_Native_R2_1232')
    return path/('critique/Alternates/Performance.blend' if t=='Snarl' else 'studio/Remaster/'+t+'.blend')
def vec(v,n=3):return [round(p,n) for p in v]
def opens(t):return openfile(seed(t))

from lab import publish
import argparse
def group_lamps(s,c,dest):
    # Keep membership constant per stage; never touch the shot file after the dry save.
    all_lamp={}
    for obj in s.objects:
        if obj.type=='LIGHT':all_lamp.setdefault(obj.data.name,[]).append(obj)
    used=sorted(all_lamp,key=lambda n:-max(o.data.energy for o in all_lamp[n]))
    groups={}
    for k,n in enumerate(used):
        obj=all_lamp[n][0]
        if k<256:idx=k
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
    save=tree.nodes.new('CompositorNodeOutputFile');save.base_path=str(dest.resolve());save.format.file_format='OPEN_EXR';save.format.color_depth='16';save.format.color_mode='RGBA';save.format.exr_codec='PIZ'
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


def check(log):
    for key,value in log.items():
        if isinstance(value,dict):
            if value.get('errors'):raise RuntimeError((key,str(value['errors'])[:1500]))
            check(value)
def marks(ctx,args):
    if args.frames:return [n for n in args.frames if any(a<=n<=b for _,a,b,_ in blocks(ctx))]
    if args.solo:return select(ctx,'single')
    out=[]
    for i,a,b,h in blocks(ctx):
        out.extend([h if a<=h<=b else (a+b)//2,a+round(.178*(b-a)),a+round(.78*(b-a))])
        if b-a>72:out.extend([a+round(.382*(b-a)),a+round(.609*(b-a))])
        if i in (5,12,28,45,58,63,64,66,68,69):out.extend([a+2,b-1])
    return sorted(set(out))
def stop(s,c,f):
    r=s.render
    x=Path(f)
    publish(s,c,x)
    return x
def take(args,t):
    c=CASES[t];dt=time.monotonic();base=Path('work/dress')/args.label
    scratch=Path('work/meters')/args.label/t
    out=Path('studio/Stages')/(t+'.blend');dry=base/(t+'.blend')
    opts={'take':t,'modes':args.mode,'label':args.label}
    if args.mode=='shoot':
        s=opens(t);s.frame_set(c['start']);bpy.context.view_layer.update()
        modules=[x for x in args.mods.split(',') if x]
        logs=loadmods(s,c,modules);check(logs);opts['edits']=logs
        opts['stage']=audit(s);atomic(base/(t+'.json'),opts)
        if not args.discard:stop(s,c,dry)
    else:
        s=openfile(dry if args.mode in ('solve','rescan') else out)
    if args.mode in ('shoot','rescan'):
        frames=marks(c,args)
        if args.nomark or not frames:return
        device=lampconfig(s,args.samples,12,args.pct,probes=True)
        s.cycles.use_denoising=True
        if args.shutter:s.render.use_motion_blur=True
        print('TEST',t,'OPTIX',device,len(frames),flush=True)
        meter(s,c,frames,scratch,True)
    elif args.mode=='solve':
        from dial import apply
        x=apply(s,c,Path('analysis')/args.label/(t+'.json'))
        opts['dimmers']=x;opts['stage']=audit(s)
        atomic(Path('analysis/Final')/(t+'.json'),opts)
        stop(s,c,out)
    if args.mode in ('solve','read') and not args.no_compare:
        lampconfig(s,args.samples,12,args.pct)
        folder=Path('work/proof')/args.label;folder.mkdir(exist_ok=True,parents=True)
        for n in marks(c,args):
            before=time.monotonic();s.frame_set(n);bpy.context.view_layer.update()
            s.render.filepath=str((folder/('%04d.png'%n)).resolve())
            bpy.ops.render.render(write_still=True,scene=s.name)
            print('PROOF',t,n,round(time.monotonic()-before,2),flush=True)
    print('DONE',t,args.mode,round(time.monotonic()-dt,2),flush=True)
def run():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=('shoot','rescan','solve','read'),default='shoot')
    p.add_argument('--label',required=True);p.add_argument('--mods',default='ballistic,standoff,borough,titan,tailor,surge,keyring')
    p.add_argument('--samples',type=int,default=10);p.add_argument('--pct',type=int,default=14);p.add_argument('--frames',type=int,nargs='+')
    p.add_argument('--takes',nargs='+',required=True);p.add_argument('--solo',action='store_true')
    p.add_argument('--shutter',action='store_true');p.add_argument('--nomark',action='store_true')
    p.add_argument('--discard',action='store_true');p.add_argument('--no-compare',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    for t in a.takes:take(a,t)
if __name__=='__main__':run()
