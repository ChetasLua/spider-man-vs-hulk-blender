"""read-only survey for Collapse, Gravity, Collision"""
import bpy
from movement import Tracks,Camera,find_cast,V
from lab import SHOTS
from bpy_extras.object_utils import world_to_camera_view as wc
from mathutils import Vector
F={'Collapse':[2030,2045,2058,2070,2100,2120,2130,2161,2185],'Gravity':[2190,2195,2219,2240,2278,2288,2294,2306,2310,2313,2317,2335],'Collision':[2395,2405,2420,2440,2451,2465]}
def apply(s,ctx):
    t=ctx['take'];cuts={q['start'] for q in SHOTS};tr={};lo,hi=ctx['start'],ctx['end']
    def bank(o):
        if o not in tr:tr[o]=Tracks(o,lo,hi,cuts)
        return tr[o]
    cast=find_cast(s,bank,{'actors':[],'preserved':[]})
    print('LV',s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.render.use_motion_blur,s.render.motion_blur_shutter,s.render.resolution_x,s.render.resolution_y)
    for f in F[t]:
        s.frame_set(f);bpy.context.view_layer.update();c=s.camera;m=c.matrix_world
        print('LK',f,c.name,'eye',[round(x,2) for x in m.translation],'fwd',[round(x,2) for x in -m.col[2].xyz],'up',[round(x,2) for x in m.col[1].xyz],'mm',round(c.data.lens,1),'shift',round(c.data.shift_x,3),round(c.data.shift_y,3),'constr',len(c.constraints),'dof',c.data.dof.use_dof,round(c.data.dof.aperture_fstop,2))
        def uv(p):
            q=wc(s,c,p);A=s.render.resolution_x/s.render.resolution_y
            return '%d,%d,%.1f'%(q.x*480,100-(q.y-.5)*480/A,q.z)
        for i,n in ((0,'S'),(1,'H')):
            r=cast[i].ob;r2=[]
            for k in ('Pelvis','Chest','Head','Forearm.L','Hand.L','Forearm.R','Hand.R','Foot.L','Foot.R'):
                b=r.pose.bones.get(k)
                if b:r2.append(k+' '+uv(r.matrix_world@b.head))
            print('LP',f,n,r.name,' | '.join(r2))
        dg=bpy.context.evaluated_depsgraph_get()
        big=f in (2058,2100,2120,2161,2195,2278,2306,2317,2451,2405)
        if not big:continue
        agg={}
        for inst in dg.object_instances:
            o=inst.object
            if o.type not in('MESH','CURVE','VOLUME','LIGHT') or not inst.show_self:continue
            try:
                if o.original.hide_render:continue
            except:pass
            if o.type=='LIGHT':
                print('LL',f,o.name[:44],round(o.data.energy,2),[round(x,1) for x in inst.matrix_world.translation]);continue
            bb=[wc(s,c,inst.matrix_world@Vector(p)) for p in o.bound_box];z=[q.z for q in bb]
            if max(z)<0:continue
            xs=[q.x*480 for q in bb if q.z>0];ys=[100-(q.y-.5)*480*s.render.resolution_y/s.render.resolution_x*1 for q in bb if q.z>0]
            x0,x1,y0,y1=max(0,min(xs)),min(480,max(xs)),max(0,min(ys)),min(200,max(ys))
            if x1-x0<14 or y1-y0<14:continue
            print('LO',f,o.type[0],o.name[:50],'|%d-%d %d-%d'%(x0,x1,y0,y1),'z%.1f..%.1f'%(min(z),max(z)),'inst' if inst.is_instance else '',len(o.data.vertices) if o.type=='MESH' else '',[m.name[:28] if m else None for m in o.data.materials][:3])
    return {}
