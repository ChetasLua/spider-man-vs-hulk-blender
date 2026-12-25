"""Clerestory in the reverse angle of the lobby, F411–455.
Freestanding built fenestration: bevelled quads and infill panes in world coordinates."""
import math,bpy
from keyring import scale,card,appearance
from mathutils import Matrix,Vector
def material(tag,hue,rough,watt=0):
    m=bpy.data.materials.new('Lantern   /   '+tag);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*hue,1.)
    bs.inputs['Roughness'].default_value=rough
    if watt:
        bs.inputs['Emission Color'].default_value=(*hue,1.)
        bs.inputs['Emission Strength'].default_value=watt
    else:bs.inputs['Metallic'].default_value=.45
    return m
def apply(s,ctx):
    if ctx['take']!='FirstStrike' or s.get('Transom'):return {}
    ret={'lights':{},'errors':[]};f=419;s.frame_set(f);bpy.context.view_layer.update()
    group=bpy.data.collections.new('17   /   The high window');s.collection.children.link(group)
    glass=material('Ice glass',(.762,.889,.945),.244,1.996)
    frame=material('Gunmetal',(.046,.051,.054),.495)
    inner=material('Steel blue',(.198,.242,.291),.433,.052)
    v=[];fs=[];slots=[]
    def box(x,y,z,a,b,c,i):
        k=len(v)
        v.extend((x+a*dx*.5,y+b*dy*.5,z+c*dz*.5) for dz in (-1,1) for dx,dy in ((-1,-1),(1,-1),(1,1),(-1,1)))
        fs.extend(tuple(k+j for j in q) for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);slots.extend([i]*6)
    width=1.42;height=2.36
    X=.351;Y=1.24;Z=2.974
    for i in range(4):
        for j in range(4):
            x=X+width*((i+.5)/4-.5);z=Z+height*((j+.5)/4-.5)
            box(x,Y+.04,z,width/4-.019,.033,height/4-.018,0)
    for i in range(5):
        side=i in [0,4];x=X+width*(i/4-.5);z=Z+height*(i/4-.5)
        box(x,Y-.007,Z,.11 if side else .031,.127 if side else .062,height+.043,1 if side else 2)
        box(X,Y-.012,z,width-.044,.131 if side else .062,.122 if side else .033,1 if side else 2)
        if side:
            box(x,Y,Z,.198,.133,height+.321,1)
            box(X,Y+.012,z,width+.399,.135,.214,1)
    box(X,Y-.052,Z-height/2,width+.36,.213,.082,2)
    # Two raked openings and the timber between. A clipped second bay travels to the edge of frame on the counter-dolly.
    original=len(v)
    tilt=Matrix.Rotation(.186,3,'Y')
    cold=[];new_faces=fs[:];new_ids=slots[:]
    for off in [-1.76,.003]:
        for xyz in v:
            r=Vector(xyz)-Vector((X,Y,Z))
            cold.append(tilt@r+Vector((X+off,Y+.027*off,Z-.193*off)))
    v=cold;fs+=list(tuple(x+original for x in z) for z in new_faces);slots+=new_ids
    mesh=bpy.data.meshes.new('17   /   Sash with sixteen lights');mesh.from_pydata(v,[],fs);mesh.update()
    for m in [glass,frame,inner]:mesh.materials.append(m)
    for poly,j in zip(mesh.polygons,slots):poly.material_index=j
    sash=bpy.data.objects.new('17   /   North • leaded clerestory',mesh);group.objects.link(sash)
    bevel=sash.modifiers.new('Eased rails','BEVEL');bevel.width=.0041;bevel.segments=2
    appearance(sash,411,455);sash.visible_shadow=False
    # Follow the dolly through the join, hiding the rolling scenery when clear.
    for f,x in [(411,-.682),(418,-.509),(423,-.176),(428,.3),(435,1.971),(441,3.582),(447,4.781),(455,5.45)]:
        sash.location.x=x;sash.keyframe_insert('location',frame=f,group='Wall truck')
    # Baffle the practicals; keep light on the breathing edge, not the suit's front.
    for o in list(s.objects):
        if o.type!='LIGHT':continue
        changes={'Web shot • warm edge':.414,'North • high clerestory':.437,'Web shot • right cheek':.513,'Web shot • clavicle edge':.817,'Projector • cool edge':1.34,'Eye • blue source':.76,'Camera-side booklight':.71,'Cove • broad daylight':.619,'Slatted sun':.859,'Shoulder rake':.464,'High glass':.761,'Giant edge':.649,'Book bounce':.601,'Slam • overhead fill':.653}
        for k,d in changes.items():
            if k in o.name:scale(o.data,'energy',d);ret['lights'][o.name]=d;break
    card(s,group,6,'Over the ear',(-.751,.282,-1.804),(.066,.012,-1.217),.62,1.23,(.594,.783,1.),58,2.38,.703)
    card(s,group,6,'Cool silver',(.821,-.162,-1.342),(.253,-.114,-1.264),.157,.276,(.605,.85,1.),52,2.09,.59)
    card(s,group,6,'West cove • undercut',(-.811,.417,-2.421),(-.15,-.02,-1.),.44,2.03,(.596,.846,1.),62,2.14,.52)
    sunset=card(s,group,6,'North spill',(-.165,.364,-1.632),(.191,.151,-1.116),.118,1.17,(.57,.815,1.),58,1.4,.9)
    for f,w in [(411,.741),(420,.69),(431,.56),(442,.571),(448,1.321),(454,3.782)]:
        sunset.data.energy=w;sunset.data.keyframe_insert('energy',frame=f)
    cam=s.camera;scale(cam.data,'dof.aperture_fstop',.442)
    # Put the warm practical back inside the scene. Move emitter and shade as a unit.
    for o in list(s.objects):
        if any(k in o.name for k in ('window-side silk practical','Near shade • tungsten','Incandescent fill','Floor shade')):
            o.delta_location+=Vector((.142,-.212,-.191))
    s.frame_set(346);bpy.context.view_layer.update()
    scale(s.camera.data,'shift_x',1.,-.0517)
    scale(s.camera.data,'shift_y',1.,.012)
    scale(s.camera.data,'lens',.97)
    card(s,group,5,'Peach against the drape',(-1.98,.391,-4.14),(-1.445,-.62,-4.811),.273,3.91,(1.,.662,.378),73,1.33)
    s.frame_set(239);bpy.context.view_layer.update()
    scale(s.camera.data,'shift_x',1.,.003)
    card(s,group,3,'Split from hall',(-1.782,1.983,-7.458),(.146,.401,-6.478),.96,48.83,(.818,.92,.959),57,1.15)
    card(s,group,3,'Edge of day',(-1.21,1.68,-7.027),(.11,.411,-6.671),.37,20.38,(.881,.933,.941),43,2.85)
    s.frame_set(156);bpy.context.view_layer.update()
    card(s,group,2,'Wire on the floor',(1.2,-.61,-1.15),(.08,-.152,-2.2),.6,.317,(1.,.524,.217),47,.889)
    s.frame_set(ctx['start']);s['Transom']='1.2';return ret
