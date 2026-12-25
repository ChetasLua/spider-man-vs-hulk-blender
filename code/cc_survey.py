"""read-only survey of a take after its module chain"""
import bpy,json
from movement import Tracks,Camera,find_cast,V
from lab import SHOTS
def apply(s,ctx):
    t=ctx['take'];cuts={q['start'] for q in SHOTS};tr={}
    lo,hi=ctx['start'],ctx['end']
    def bank(o):
        if o not in tr:tr[o]=Tracks(o,lo,hi,cuts)
        return tr[o]
    out={'actors':[],'preserved':[]};cast=find_cast(s,bank,out)
    cam=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
    fr={'Inversion':[1392,1397,1402,1409,1416,1423,1431,1440,1450,1458,1466,1474,1481,1490,1498,1506,1512,1516],
        'Breakout':[1168,1172,1178,1184,1190,1196,1202,1294,1301,1310,1320,1329,1338,1387]}[t]
    print('LK cams',[(a,b.name) for a,b in cam])
    for f in fr:
        ob=next(b for a,b in reversed(cam) if a<=f);c=Camera(ob,bank(ob),bank(ob.data),f)
        print('LK',f,ob.name,'eye',[round(x,2) for x in c.p],'fwd',[round(x,2) for x in c.q@V(0,0,-1)],'up',[round(x,2) for x in c.q@V(0,1,0)],'mm',round(c.l,1),'shift',round(c.sx,3),round(c.sy,3))
        for i,n in ((0,'S'),(1,'H')):
            p=cast[i].pose(f);r=[]
            for k in ('Pelvis','Chest','UpperArm.L','Forearm.L','Hand.L','UpperArm.R','Forearm.R','Hand.R','Shin.L','Foot.L','Shin.R','Foot.R'):
                q=c.uv(p.at(k));r.append('%s %s'%(k,'-' if q is None else '%d,%d,%.2f'%(q.x/2,q.y/2,q.z)))
            q=c.uv(p.skull());r.append('skull '+('-' if q is None else '%d,%d,%.2f'%(q.x/2,q.y/2,q.z)))
            print('LK  ',n,' | '.join(r),'W',[round(x,2) for x in p.at('Chest')])
    s.frame_set(fr[len(fr)//2]);bpy.context.view_layer.update()
    for o in s.objects:
        if o.hide_render:continue
        d=o.dimensions
        if o.type in('MESH','EMPTY') and (max(d)>.8 or o.instance_collection):
            c=o.matrix_world.translation
            print('LO',o.type,o.name[:60],'|',[round(x,1) for x in d],[round(x,1) for x in c],o.parent.name[:20] if o.parent else '',(len(o.data.vertices),[m.name[:40] if m else None for m in o.data.materials][:4]) if o.type=='MESH' else o.instance_collection and o.instance_collection.name)
        if o.type=='LIGHT':print('LL',o.name[:50],o.data.type,round(o.data.energy,2),[round(x,2) for x in o.data.color],[round(x,1) for x in o.matrix_world.translation])
    for i in cast:
        rig=cast[i].ob
        for o in s.objects:
            if o.type=='MESH' and o.parent==rig:
                ks=o.data.shape_keys;print('LM',o.name[:60],len(o.data.vertices),[m.name[:34] if m else None for m in o.data.materials][:3],[k.name[:34]+':%.2f'%k.value for k in ks.key_blocks] if ks else '')
    print('LV',s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.render.use_motion_blur,s.render.motion_blur_shutter)
    return {}
