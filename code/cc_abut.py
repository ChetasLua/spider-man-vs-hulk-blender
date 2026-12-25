"""Breakout, after hinge: his back close to the lens (22), the lit window wall,
whip and debris (23), dark dust and a deeper city (25)."""
import bpy,math
import numpy as np
from random import Random
from math import radians
from mathutils import Vector,Quaternion
from movement import Tracks,Camera,find_cast,V,X,Y,Z,suf,ease
from ballistic import spline
from hinge import beacon,line,CUTS
from windlass import cloud
from lightbook import opower
from keyring import card,appearance
import cc_rubble as K
# middle of the shoulders and its depth
BACK=[(1168,336,150,1.36),(1172,384,166,1.27),(1178,292,184,1.17),(1184,384,170,1.22),(1190,345,166,1.36),(1196,300,122,1.95),(1201,232,106,3.0)]
def acting(s,out):
    tr={};cuts={a for _,a,b in CUTS}
    def bank(o):
        if o not in tr:tr[o]=Tracks(o,1168,1391,cuts)
        return tr[o]
    cast=find_cast(s,bank,out);cams={}
    marks=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera)
    for f in range(1168,1392):
        ob=next(b for a,b in reversed(marks) if a<=f);c=Camera(ob,bank(ob),bank(ob.data),f)
        if f<=1200:
            h=cast[1].pose(f);w=1.-ease(f,1191,1201);n=1.-ease(f,1191,1201)
            keys=[(k,Quaternion(c.q@X,radians(a*n))@h.rot(k)) for k,a in(('Pelvis',-10.),('Spine',-15.),('Chest',-20.),('Neck',-26.),('Head',-30.))]
            for k,q in keys:h.rotate(k,q)
            mid=(h.at('UpperArm.L')+h.at('UpperArm.R'))*.5;x,y,d=spline(f,BACK)
            h.move((beacon(c,x,y,d)-mid)*w);h.write()
            if f in(1168,1178,1190,1196):out.setdefault('back',{})[f]=[[round(v,2) for v in line(c,h.at(k))] for k in('UpperArm.L','UpperArm.R','Head')]
        if 1318<=f<=1338:
            # the operator is hit by the same wall: a decaying vertical shake
            a=ease(f,1318,1324)*(.75*(-1)**f+.6*math.sin(f*2.17));b=ease(f,1318,1323)*.34*math.sin(f*2.71+1.1)
            c.write(q=c.q@Quaternion(X,radians(a))@Quaternion(Y,radians(b)))
        cams[f]=c
    out['keys']=sum(t.commit() for t in tr.values());return cams
def front(s,col,cams,out):
    """A regular bay of stone piers, spandrels and lit blinds. Around the point of
    impact it stands only until the wall breaks."""
    rng=Random(2323);u=rng.uniform
    pier=K.stone('Bay pier',(.10,.095,.10),(.215,.205,.205),2.);dark=K.stone('Bay reveal',(.012,.015,.018),(.03,.035,.04))
    def lit(n,c,e):
        m=bpy.data.materials.new('CC | '+n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value=(*c,1.);b.inputs['Roughness'].default_value=.5;b.inputs['Emission Color'].default_value=(*c,1.);b.inputs['Emission Strength'].default_value=e;return m
    blinds=[lit('Blind day',(.80,.84,.82),.46),lit('Blind half',(.52,.57,.57),.36),lit('Glass sky',(.10,.14,.17),.10)];bar=lit('Sash',(.045,.055,.065),0.)
    mats=[pier,dark,*blinds,bar]
    sets={'stay':([],[],[]),'break':([],[],[])}
    def box(k,x0,x1,z0,z1,y0,y1,m):
        v,f,i=sets[k];n=len(v)
        v+=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
        f+=[tuple(n+q for q in t) for t in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))];i+=[m]*6
    W,Hh=2.42,3.35
    for a in range(-6,6):
        x=a*W+.35
        for b in range(-3,24):
            z=b*Hh-.4;k='break' if -2.9<x+W/2<4.9 and -1.6<z+Hh/2<6.6 else 'stay'
            wide=.62 if a%2 else .34
            box(k,x-wide/2,x+wide/2,z,z+Hh,-.47,-.13,0)
            box(k,x+wide/2,x+W-.17,z,z+.82,-.30,-.13,0);box(k,x+wide/2,x+W-.17,z+.82,z+Hh,-.150,-.13,1)
            x0,x1=x+wide/2+.09,x+W-.26;z0,z1=z+.92,z+Hh-.09;mid=(x0+x1)/2
            for p,q in((x0,mid-.03),(mid+.03,x1)):
                m=2 if rng.random()<.60 else 3 if rng.random()<.6 else 4;cut=z0+(z1-z0)*(0. if rng.random()<.45 else u(.15,.6))
                box(k,p,q,cut,z1,-.165,-.152,m)
                if cut>z0:box(k,p,q,z0,cut-.02,-.165,-.152,4)
            box(k,mid-.03,mid+.03,z0,z1,-.215,-.15,5);box(k,x0,x1,(z0+z1)/2-.02,(z0+z1)/2+.02,-.205,-.15,5)
            for p in(x0+.25*(x1-x0),x0+.75*(x1-x0)):box(k,p-.012,p+.012,z0,z1,-.19,-.15,5)
            for p in(x0-.05,x1):box(k,p,p+.05,z0,z1,-.225,-.15,5)
    for k,(v,f,i) in sets.items():
        me=bpy.data.meshes.new('CC bay '+k);me.from_pydata(v,[],f);me.update()
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',i);o=bpy.data.objects.new('CC | Window bays • '+k,me);col.objects.link(o);appearance(o,1294,1305 if k=='break' else 1338)
    # no broken masonry before he reaches the wall
    n=0
    for o in s.objects:
        if o.type=='MESH' and ('shear faces' in o.name or o.name.startswith('Impact ')) and o.animation_data is None:
            for f,h in((1293,False),(1294,True),(1338,True),(1339,False)):
                o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
            for fc in o.animation_data.action.fcurves:
                for q in fc.keyframe_points:q.interpolation='CONSTANT'
            n+=1
    out['held back']=n
def debris(s,col,cams,out):
    rng=Random(913);u=rng.uniform
    mats=[K.stone('Spall dark',(.018,.02,.022),(.06,.065,.07)),K.stone('Spall face',(.06,.062,.064),(.17,.17,.165))]
    def shower(f0,f1,n,x,y,d,size,speed,g=4.):
        for i in range(n):
            f=f0 if i%3 else min(f1-6,f0+rng.randrange(0,10));k=u(*size)*(2.2 if i%10==0 else 1.);c=cams[f]
            p=beacon(c,u(*x),u(*y),u(*d));v=c.q@Vector((u(-1.,.35),u(-.5,.8),u(-.3,.5)))*speed*u(.4,1.)
            o=K.place(col,'Spall',K.chunk(rng,k,.35),mats[i%2],f,f1);K.fly(o,list(range(f-1,f1+2)),p,v,V(u(0,6),u(0,6),u(0,6)),V(u(-7,7),u(-7,7),u(-7,7)),g)
    shower(1294,1310,60,(215,320),(0,60),(9.,14.),(.012,.05),1.2,1.)
    shower(1306,1326,80,(210,340),(5,130),(3.6,5.6),(.010,.040),2.6)
    shower(1320,1338,95,(20,360),(5,190),(2.2,4.4),(.008,.030),2.2)
    shower(1333,1338,40,(0,220),(5,180),(1.2,2.6),(.006,.020),1.4)
    shower(1375,1391,46,(250,440),(0,150),(2.8,4.4),(.008,.034),1.1)
def finish(s,col,cams,out):
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        nt=m.node_tree
        if 'Skin   •   live' in m.name:
            for n in nt.nodes:
                # lime powder and mud read as moss in close shots
                if n.type=='MAP_RANGE' and n.label=='Dry fingertips':n.inputs[4].default_value=.03
                if n.type=='MAP_RANGE' and n.label=='Mud between tendons':n.inputs[3].default_value=.86;n.inputs[4].default_value=1.05
        if m.name.startswith('The hinge • Sill powder'):opower(m,.22,('Density',))
        if 'limestone in suspension' in m.name:opower(m,.35,('Density',))
    out['tone']=K.tint(lambda n:'live tissue' in n and any(k in n for k in('Skin','Face','Vein','Fold','Lip')),(.74,.66,.62),.86)
    names=[(m.name,n.label) for m in bpy.data.materials if m.use_nodes and 'Skin   •   live' in m.name for n in m.node_tree.nodes if n.type=='MAP_RANGE'];out['ramps']=names
    rec=bpy.data.collections.get('The hinge | carrier return')
    s.frame_set(1178);bpy.context.view_layer.update()
    for n,p,t,z,w,c in(('Window over the back',(.9,1.0,-1.6),(.1,-.35,-1.1),.8,3.2,(.90,.95,1.)),('Soft top on the back',(-.5,.9,-.5),(-.1,-.4,-1.1),.7,1.5,(1.,.94,.84))):
        o=card(s,col,22,n,p,t,z,w,c,95.,1.);o.animation_data_clear();appearance(o,1168,1200)
        if rec:o.light_linking.receiver_collection=rec
    c=cams[1385]
    def at(x,y,d):return tuple(beacon(c,x,y,d))
    cloud(col,'CC plume core',at(372,30,4.7),(1.05,.66,1.45),(.030,.034,.037),10.,[(1375,.75),(1383,1.),(1391,1.1)],(1375,1391),(.05,-.05,.5))
    cloud(col,'CC plume skirt',at(392,125,4.6),(.80,.50,1.20),(.045,.05,.053),6.,[(1375,.8),(1391,1.1)],(1375,1391),(.05,-.05,.35))
    # Distant blocks: broken roof tones instead of one pale tile pattern
    rng=np.random.default_rng(71);n=0
    for o in s.objects:
        if o.type!='MESH' or not any(k in o.name for k in('Massing','Pale brick','Across the water')):continue
        a=o.data.color_attributes.get('Facade tint')
        if not a or a.domain!='CORNER' and a.domain!='POINT':continue
        me=o.data;co=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        if a.domain=='CORNER':
            ix=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',ix);co=co[ix]
        v=np.empty((len(a.data),4),'f');a.data.foreach_get('color',v.ravel())
        tab=rng.uniform(.16,1.0,4096)**1.5;key=(np.floor(co[:,0]/31.).astype(int)*73856093^np.floor(co[:,1]/27.).astype(int)*19349663)&4095
        v[:,:3]*=(tab[key]*.72+.05)[:,None]*np.array([.88,.97,1.10],'f');a.data.foreach_set('color',v.ravel());n+=1
    out['city']=n
    for fc in s.animation_data.action.fcurves:
        if fc.data_path=='render.motion_blur_shutter':
            for k in fc.keyframe_points:
                if 1295<=k.co.x<=1337:k.co.y=.60
                if k.co.x==1338:k.co.y=.42
            fc.update()
def apply(s,ctx):
    if ctx['take']!='Breakout' or s.get('cc_abut'):return {}
    out={'actors':[],'preserved':[]};col=bpy.data.collections.new('CC / Abutment');s.collection.children.link(col)
    cams=acting(s,out);front(s,col,cams,out);debris(s,col,cams,out);finish(s,col,cams,out)
    s['cc_abut']=1;s.frame_set(1168);bpy.context.view_layer.update();print('CC',{k:v for k,v in out.items() if k not in('actors','preserved')},flush=True);return out
