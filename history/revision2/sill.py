"""21 / catch. True orbit past a fixed pier, foreshortened upper arm and
wrist, mechanics locking over the forearm. All units are metres."""
from math import sqrt
from mathutils import Quaternion,Matrix
from movement import X,Y,Z,V,R,unit,ease,beat,rail,find_cast,Tracks,Camera
from air import focus
from lighting import area
import bpy

# Lens-plane marks, hand measured per change of direction.
#         elbow, wrist, central mullion
marks = [(1151,57,125,75,108,118),(1152,60,114,78,98,121),
(1153,64,110,81,83,128),(1154,69,109,86,68,142),
(1155,78,118,99,49,164),(1156,84,135,105,49,188),
(1157,91,150,108,63,212),(1158,99,171,112,70,246),
(1159,113,185,122,80,275),(1160,127,197,133,92,300),
(1161,133,190,141,83,329),(1162,134,183,139,75,350),
(1163,136,166,128,63,363),(1165,138,170,121,56,377),
(1167,148,173,130,59,401)]

def sphere(c,p,x,y,r,side):
    d=unit(c.q@V((x*2.-480.+960.*c.sx)*c.width/(960.*c.l),
                 (200.5-2.*y+960.*c.sy)*c.width/(960.*c.l),-1.))
    a=p-c.p
    m=a.dot(d)
    g=c.p+d*(m+side*sqrt(max(.00001,r*r-(a-d*m).length_squared)))
    return p+unit(g-p)*r

def light(sc):
    for o in sc.objects:
        if o.name.startswith('Pier'):o.hide_render=True;o.hide_viewport=True
        if o.name.startswith('Southern skylight'):o.scale.x=1.138
        if 'stair bay' in o.name and o.type=='MESH':
            for v in o.data.vertices:
                x,y,z=v.co
                if 2.502<y<3.117:
                    if x>1.36:v.co.x+=.708
                    elif x<-.51:v.co.x-=.173
                    elif .18<x<1.:v.co.x=.564+(x-.564)*.889
            o.data.update()
        if o.type!='LIGHT' or o.name.startswith('GX'):continue
        s=o.name
        o.data.energy*=.201 if 'east' in s or 'Slate' in s else .53 if 'Rim' in s else .39
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        for n in m.node_tree.nodes:
            if 'Stairwell  /  sky' in m.name and n.type=='EMISSION':
                n.inputs['Strength'].default_value*=.391
                n.inputs['Color'].default_value=(.59,.935,.965,1.)
            if n.type!='BSDF_PRINCIPLED':continue
            if any('A2 · '+k in m.name for k in ['Dark','Cold','Lip']):
                n.inputs['Emission Color'].default_value=(.143,.206,.291,1.)
                n.inputs['Emission Strength'].default_value=.057 if 'Dark' in m.name else .1
            if 'Optical grille' in m.name:
                n.inputs['Emission Strength'].default_value*=.173
                n.inputs['Specular IOR Level'].default_value=.14
            if 'Structural knit' in m.name or 'Optical grille' in m.name:
                n.inputs['Roughness'].default_value=.57
                n.inputs['Specular IOR Level'].default_value=.17
    area(sc,'Raking window trim',(-.77,1.024,2.46),(.401,2.68,2.35),(1.43,1.16),14.,(.62,.744,.927),102)
    area(sc,'Forearm bounce',(-1.126,-.41,1.92),(-.376,-.177,1.65),(.39,.74),1.15,(.307,.553,.772),92)
def apply(scene,ctx):
    if ctx['take']!='Catch':return {}
    first,last=ctx['start'],ctx['end']
    store={}
    r={'actors':[],'preserved':[],'marks':{}}
    def bank(o):
        if o not in store:store[o]=Tracks(o,first,last,{first})
        return store[o]
    cast=find_cast(scene,bank,r)
    cam=scene.camera
    light(scene)
    centre=V(.564,2.68,2.19)
    gx=scene.objects.get('GX | CONTROL')
    silks=[o for o in scene.objects if o.name.startswith('Trailing pickup')]
    if gx:gx.rotation_mode='QUATERNION'
    for f in range(first,last+1):
        s=cast[0].pose(f)
        c=Camera(cam,bank(cam),bank(cam.data),f)
        q=c.q
        x,y,u,v,bay=rail(f,marks)
        x+=8.-5.*ease(f,1154,1157)
        y+=7.*beat(f,1154,1156,1157,1159)+14.*ease(f,1161,1163)
        v+=13.*beat(f,1151,1153,1155,1158)+22.*ease(f,1159,1163)
        bay-=9.*(1.-ease(f,1153,1157))+13.*ease(f,1161,1163)
        original=s.at('Hand.R').copy()
        p=s.at('UpperArm.R');e=s.at('Forearm.R')
        elbow=sphere(c,p,x,y,(p-e).length,-1.)
        wrist=sphere(c,elbow,u,v,(e-original).length,1.)
        s.ik(-1,False,wrist,elbow,1.,rebuild=True,keep_tip=True)
        a=ease(f,1155,1159)
        rise=ease(f,1160,1165)
        recoil=beat(f,1156,1159,1160,1164)
        s.wrist(-1,q@V(.372-.325*rise,1.,-.15+.33*rise),q@V(-.848,-.07,.494),a*.52)
        s.fingers(-1,(.29+.135*recoil-.15*rise,.48-.32*rise,.61-.39*rise,.66-.33*rise,.27),7.5+3.*rise,a)
        s.rotate('Head',s.rot('Head')@R(7.84,-5.2,2.3),1.-ease(f,1158,1160))
        s.rotate('Head',s.rot('Head')@R(-6.2,3.5,-2.),ease(f,1159,1162))
        # Re-seat the sprung housing. The socket itself remains on the right hand.
        slide=ease(f,1154,1157)
        if gx:
            bank(gx).push('location',f,(-(.111+.011*rise)*slide,0.,.002*slide),gx.location)
            bank(gx).push('rotation_quaternion',f,Quaternion(X,-.77*slide),gx.rotation_quaternion)
            bank(gx).push('scale',f,(1.-.102*slide,1.-.036*slide,1.-.036*slide),gx.scale)
            for k,goal in [('deploy',.063),('grip',.074),('jaw',.73),('charge',.026)]:
                key='["'+k+'"]'
                if k in gx:
                    d=bank(gx).read(key,f,(gx[k],))[0]
                    bank(gx).push(key,f,(d+(goal-d)*a,),(gx[k],))
        # Orbit the action in a fixed set. Match the brick reveal without
        # translating any scenery. Carry the 3D slack tether at both endpoints.
        delta=s.at('Hand.R')-original
        drift=beat(f,1155,1157,1158,1162)
        shift=V(-.554,.008,-.077)*drift
        pivot=s.at('Chest').copy()
        angle=0.
        def sample(phi):
            inverse=Quaternion(Z,-phi)
            return c.uv(pivot+inverse@(centre-pivot-shift)).x*.5
        for _ in range(4):
            d=sample(angle);slope=(sample(angle+.002)-d)*500.
            if abs(slope)>30.:angle=max(-.51,min(.51,angle+(bay-d)/slope))
        orbit=Quaternion(Z,angle)
        s.rotate('Pelvis',orbit@s.rot('Pelvis'))
        s.move(pivot+shift-s.at('Chest'))
        stage=c.back(0.,24.*ease(f,1161,1164),c.uv(pivot).z)
        c.write(p=pivot+shift+orbit@(c.p+stage-pivot),q=orbit@q)
        for line in silks:
            bank(line).push('location',f,pivot+shift+orbit@(delta-pivot),line.location)
            bank(line).push('rotation_euler',f,(0.,0.,angle),line.rotation_euler)
        focus(c,c.uv(s.skull()).z-.14,1.12)
        s.write()
        r['marks'][f]=[round(angle,4)]+[list(c.uv(s.at(n))) for n in ('Hand.R','Forearm.R','Index.03.R')]
    r['keys']=sum(x.commit() for x in store.values())
    # The cuff has a sliding wrist mount. Derive a bone-local transform
    # from the evaluated radius/ulna axis; the fingers are free to bend.
    if gx:
        rig=cast[0].ob
        t=Tracks(gx,first,last,{first})
        for f in range(first,last+1):
            scene.frame_set(f);bpy.context.view_layer.update()
            mat=gx.parent.matrix_world@gx.matrix_parent_inverse
            a=rig.matrix_world@rig.pose.bones['Hand.R'].head
            b=rig.matrix_world@rig.pose.bones['Forearm.R'].head
            c=cam.matrix_world.to_quaternion()
            vec=unit(a-b)
            axial=unit((c@V(-.884,.053,.471)))
            lateral=unit(axial.cross(vec))
            rot=Matrix((vec,lateral,vec.cross(lateral))).transposed().to_quaternion()
            q=mat.to_quaternion().inverted()@rot
            mix=ease(f,1154,1157)
            distance=.126+.023*ease(f,1158,1163)
            offset=unit(c@X)*(.17-.055*(f-1151)) if f<=1154 else X*0.
            prev=mat.inverted()@(mat.translation+offset)
            target=mat.inverted()@(a-vec*distance)
            t.push('location',f,prev.lerp(target,mix),gx.location)
            t.push('rotation_quaternion',f,Quaternion().slerp(q,mix),gx.rotation_quaternion)
        r['keys']+=t.commit()
    # Individually fit the five travelling slack mesh keys in evaluated world space.
    # The first and final ring of each strand meet the wrist and cuff respectively.
    for line in silks:
        keys=line.data.shape_keys
        if keys is None:continue
        for j,b in enumerate(keys.key_blocks):
            if j>=5:break
            scene.frame_set(1151+j);bpy.context.view_layer.update()
            rig=cast[0].ob
            inv=line.matrix_world.inverted()
            hand=rig.matrix_world@rig.pose.bones['Hand.R'].head
            target=gx.matrix_world.translation
            da=inv@hand-b.data[0].co
            db=inv@target-b.data[-1].co
            for i,vtx in enumerate(b.data):
                t=i/(len(b.data)-1.)
                vtx.co+=da*(1.-t)+db*t
        line.data.update()
    scene.frame_set(first);return r
