"""S42–44 / east face, six storeys of shear.
Native FK, lens tracks, mandibular mechanism, weather and city miniature.
Rig lengths, hand pressure, web ties and individual fracture sites are in metres.
"""
from collections import Counter
from types import SimpleNamespace
import math
from math import sin,cos,radians,sqrt
from random import Random
import bpy
import numpy as np
from mathutils import Vector as V,Quaternion
import movement as M
from movement import X,Y,Z,suf,unit,limit,align,planar,ease,beat,R
from ballistic import spline
from keyring import scale,card
import anatomy_hulk as H
from express import read,write

STAMP='R3 / East face • falling purchase'
CUTS=((42,2028,2066),(43,2067,2123),(44,2124,2187))

def socket(p,key,xyz):
    return p.at(key)+p.rot(key)@(V(xyz)-p.r.rest[key].translation)*p.world.to_scale().x

def find_units(sc,shot):
    name=str(shot)+' / '
    return next(o.instance_collection for o in sc.objects if o.instance_collection and ' '.join(o.name.split()).startswith(name))


def pressure(out,sc,rig):
    """A cut-local fingertip silhouette, derived from the four articulated
    bone paths. The bearing surfaces and tips stay fixed; the knuckle and
    the dorsal side broaden under load. The nail bed rides the same delta."""
    g=H.g;gate=H.gate
    for o in sc.objects:
        if o.type!='MESH' or o.parent!=rig:continue
        tag=H._inspect(o,False,False)
        if not tag or tag[1] not in ('body','hand','nail'):continue
        v=H._basis(o.data)
        x,y,z=v.T
        delta=np.zeros_like(v)
        if tag[1]=='body':
            # Pronator, long radial tendons, and the two heads of biceps.
            # Work in the rotating A-pose, with a soft elbow and cuff guard.
            a=-x
            arm=(a-.456)*.7547096-(z-2.226)*.656059
            dep=(a-.456)*.656059+(z-2.226)*.7547096
            run=(a-.87109)*.642788-(z-1.86517)*.766044
            rise=(a-.87109)*.766044+(z-1.86517)*.642788
            q=-y-.02
            t=np.arctan2(rise,q)
            u=np.arctan2(dep,q)
            radius=np.maximum(.062,np.hypot(rise,q))
            n=H._field(x,y,z,.037,551)
            span=gate(run,-.021,.063)*gate(run,.44,.31)*gate(a,.691,.827)
            shoulder=gate(arm,-.185,.021)*gate(arm,.556,.451)*gate(a,.29,.423)
            press=.0221*g(run-.187,.227)+.0056*np.cos(8.*t-5.3*run)+.0016*n
            # A narrow vein and a softer skin trough beneath each fork.
            for k in range(6):
                curve=1.053*k+.257*np.sin(15.2*run+k)+.049*np.sin(48.2*run+1.4*k)+n*.093
                p=2.*radius*np.sin(.5*(t-curve-.48*run))
                press+=.0113*g(p,.0119)-.0039*g(p,.023)
                split=2.*radius*np.sin(.5*(t-curve+2.411*(run-.191)-.48*run))
                press+=.0056*g(split,.008)*gate(run,.2,.251)
            bundle=press*span/radius
            cap=g(arm-.081,.14);crest=g(arm-.323,.166)
            ridge=(.0099+.0051*np.sin(8.*u-2.16*arm))*crest+.0098*cap+.0025*n
            ridge-=.0073*g(arm-.212-.021*np.sin(u*1.79),.025)
            peak=ridge*shoulder/np.maximum(.071,np.hypot(dep,q))
            delta=H.xyz(-.766044*rise*bundle-.656059*dep*peak,-q*(bundle+peak),
                        .642788*rise*bundle+.7547096*dep*peak)
            # Fold the biceps into the inner elbow under compression.
            # This additional ring only runs over the articulated hinge,
            # never across the open wrist or independent hand.
            ease_ring=g(run+.009,.091)*gate(a,.638,.759)
            bridge=.0224*ease_ring/np.maximum(.093,np.hypot(rise,q))
            delta+=H.xyz(-.766044*rise*bridge,-q*bridge,.642788*rise*bridge)
            if not o.library and not o.data.library:
                group=o.vertex_groups.new(name='Ledge / flexion line')
                for i in range(1,9):
                    ids=np.nonzero(np.rint(8.*ease_ring)==i)[0].tolist()
                    if ids:group.add(ids,i/8.,'REPLACE')
                mod=o.modifiers.new('Ledge / compressed elbow pad','SMOOTH')
                mod.vertex_group=group.name;mod.factor=.569;mod.iterations=11
                for f,t in ((2028,.662),(2066,.662),(2067,.225),(2111,.225),(2115,0.)):
                    mod.factor=t;mod.keyframe_insert('factor',frame=f)
        else:
            for j,digit in enumerate(('Index','Middle','Ring','Little')):
                start=np.asarray(rig.data.bones[digit+'.01.R'].head_local,'f')
                end=np.asarray(rig.data.bones[digit+'.03.R'].tail_local,'f')
                length=np.linalg.norm(end-start)
                if length<.08:continue
                axis=(end-start)/length
                back=-np.cross(np.array((0.,-1.,0.),'f'),axis)
                back/=max(.01,np.linalg.norm(back))
                transverse=np.cross(axis,back)
                loc=v-start
                d,u,w=loc@axis/length,loc@back,loc@transverse
                rad=np.hypot(w,u)
                strength=gate(d,-.27,.021)*gate(d,1.03,.87)*gate(rad,.046,.027)
                width=.25+.053*g(d-.395,.126)
                pulse=.007+.0051*g(d-.431,.08)+.0031*g(d-.752,.059)
                raise_up=pulse*strength*gate(u,-.007,.011)
                sides=np.clip(w*width,-.0079,.0079)*strength*gate(u,-.024,-.008)
                delta+=raise_up[:,None]*back+sides[:,None]*transverse
        size=np.linalg.norm(delta,axis=1)
        if size.max()<1.e-6:continue
        delta*=np.minimum(1.,.031/np.maximum(.000001,size))[:,None]
        active=o.active_shape_key_index
        if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
        obj=o.shape_key_add(name='Ledge / finger pressure and flexor load',from_mix=False)
        obj.relative_key=o.data.shape_keys.reference_key
        obj.data.foreach_set('co',np.ascontiguousarray(v+delta,'f').ravel())
        for f,w in ((2028,.78),(2034,.937),(2043,.839),(2048,.922),(2058,1.),
                  (2066,.89),(2078,.835),(2106,1.),(2112,.524),(2116,.0),(2187,.0)):
            obj.value=w;obj.keyframe_insert('value',frame=f,group='Ledge / hardpoint')
        o.active_shape_key_index=active
        out.setdefault('contact_sculpt',[]).append(o.name)

def lip(sc,col,out):
    """Real undercut in the near course: fingers sit against the dark
    backing and the broken front edge occludes the last few millimetres."""
    from lightbook import Build,material
    from mathutils import Euler
    rng=Random(842);u=rng.uniform
    shade=material('Ledge • charcoal edge',(.093,.112,.137),.827,.102,0.,9.21)
    chip=material('Ledge • broken corner',(.149,.157,.173),.722,.063,0.,17.117)
    seam=material('Ledge • recessed reveal',(.025,.029,.034),.884,.053)
    b=Build(sc,col,42,'A grip in the stone')
    b.box((1.787,-.13,1.617),(1.078,.103,.864),shade)
    b.box((1.802,-.113,2.069),(1.113,.113,.041),seam)
    b.box((1.801,-.146,2.052),(1.059,.073,.015),chip)
    b.box((1.218,-.113,1.871),(.119,.102,.403),seam)
    for _ in range(93):
        h=u(.006,.031)
        x=u(1.267,1.753)
        z=2.041+u(-.029,.017)
        r=Euler((u(-.46,.46),u(-.41,.41),u(-.58,.59))).to_matrix()
        b.shard((x,-.167,z),2.1*h,.62*h,.67*h,chip if rng.random()<.41 else shade,r)
    for _ in range(4):
        root=V((u(1.24,1.35),-.182,2.047))
        for i in range(8):
            q=root+V((u(-.008,.034),0.,-u(.012,.046)))
            b.rod(root,q,.0037-.00033*i,seam)
            root=q
    piece=b.done(.00106)
    piece.location.x=.073
    out['mortar']=len(piece.data.polygons)


def panes(sc,col,out):
    """Recessed steel reveal and a blown-out casement. The ragged opening
    looks into a shadow box rather than a painted crack in the glazing."""
    from lightbook import Build,material
    from mathutils import Euler
    Rn=Random(1037);u=Rn.uniform
    rail=material('Cordon / blue steel edge',(.077,.099,.119),.351,.762,.012,24.)
    frame=material('Cordon / zinc cap',(.164,.187,.199),.41,.577,.008,31.)
    lit=material('Cordon / storm in glass',(.054,.067,.079),.429,.231,.029,5.4)
    shade=material('Cordon / blind',(.177,.151,.136),.837,.24,.012,2.8)
    black=material('Cordon / open bay',(.0067,.0079,.009),.872,.013,.004)
    split=material('Cordon / splinters',(.196,.267,.293),.31,.478,.047)
    b=Build(sc,col,42,'Open casement • torn reveal')
    def bx(x,y,z,w,d,h,m):b.box((x,y,z),(w,d,h),m)
    # The side of the extrusion picks up a thin reflection on a bevel.
    bx(1.764,-.129,2.67,.988,.041,1.319,black)
    for x in (1.315,2.109):
        bx(x,-.162,2.741,.076,.099,1.406,rail)
        bx(x-.024,-.218,2.741,.016,.011,1.371,frame)
        bx(x+.011,-.212,2.731,.023,.012,1.402,black)
    bx(1.759,-.158,2.442,.767,.085,.062,rail)
    bx(1.764,-.207,2.46,.824,.012,.009,frame)
    bx(1.755,-.188,2.072,.767,.061,.029,rail)
    bx(1.762,-.161,2.863,.743,.014,.754,lit)
    bx(1.627,-.173,2.888,.422,.007,.756,shade)
    bx(1.795,-.157,2.194,.374,.011,.343,lit)
    bx(1.438,-.153,2.22,.046,.011,.357,lit)
    bx(1.61,-.171,2.245,.027,.021,.341,rail)
    for k in range(19):
        t=u(0.,1.)
        z=2.061+.342*t
        r=Euler((u(-.3,.3),u(-.4,.4),u(-.8,.8))).to_matrix()
        x=1.456 if k%3==0 else 1.591
        w=u(.009,.026)
        b.shard((x,-.173,z),w,.0041,w*.81,split if k%4==0 else lit,r)
    for k in range(7):
        start=V((1.697,-.169,2.331))
        angle=math.tau*(k/7.+.007)
        dr=V((cos(angle),0.,sin(angle)))
        for j in range(6):
            pt=start+dr*u(.006,.021)+V((u(-.007,.007),0.,u(-.006,.006)))
            b.rod(start,pt,.0017-j*.00021,split)
            start=pt
    piece=b.done(.00122)
    piece.location.x=.191
    out['casement']=len(piece.data.polygons)

def polar(sc):
    """A long break in the lower cloud deck. The same angular irradiance
    illuminates the skin and windows; no camera or object lookup is used."""
    from anatomy_spider import Nodes
    if not sc.world or not sc.world.use_nodes:return
    nt=sc.world.node_tree
    u=Nodes(nt)
    bg=next((n for n in nt.nodes if n.type=='BACKGROUND' and n.inputs['Color'].is_linked),None)
    if bg is None:return
    old=bg.inputs['Color'].links[0].from_socket
    env=u.node('TexCoord','Windward hemisphere')
    up=u.node('SeparateXYZ','Sky normal')
    u.put(up,0,env.outputs['Normal'])
    altitude=u.scalar('ABSOLUTE',up.outputs[2])
    hi=u.smooth(altitude,.064,.443,.0,1.,'Near the zenith')
    tint=u.mix(hi,(1.016,1.022,1.01,1.),(.527,.617,.694,1.),'Blue slate above')
    amount=u.node('Value','Shaft of daylight')
    for f,k in [(2028,.873),(2066,.873),(2067,.16),(2123,.16),(2124,.082),(2187,.082)]:
        amount.outputs[0].default_value=k
        amount.outputs[0].keyframe_insert('default_value',frame=f)
    out=u.mix(amount.outputs[0],old,tint,'Break in the mist','MULTIPLY')
    u.put(bg,'Color',out)
    for i,n in enumerate(u.created):n.location=(bg.location.x-1280.+(i%7)*174.,bg.location.y-328.-216.*(i//7))

def shade(sc):
    """The cool wall reflection disappears under the cowl when he looks
    down. Block the white diffuser and the reflected hard point together."""
    from anatomy_spider import Nodes
    pants={mat for ob in sc.objects if ob.type=='MESH' and
           any(tag in ob.name.lower() for tag in ('torn corduroy','waistband','belt loops','fly and'))
           for mat in ob.data.materials if mat}
    for m in bpy.data.materials:
        if not m.use_nodes or m.library:continue
        visor='Optical grille' in m.name
        body='Structural knit' in m.name
        stone='Ashlar' in m.name
        hair='Lock   •   live' in m.name
        skin='Skin   •   live' in m.name
        if not (visor or body or stone or hair or skin or m in pants):continue
        nt=m.node_tree
        bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not bs:continue
        u=Nodes(nt)
        def back(name):
            pin=bs.inputs[name]
            return pin.links[0].from_socket if pin.is_linked else pin.default_value
        def tint(name,c):
            old=back(name)
            u.put(bs,name,u.mix(1.,old,(*c,1.),'Tone on the wet surface','MULTIPLY'))
        if m in pants:
            wear=u.noise(u.node('TexCoord','Seam space').outputs['Generated'],14.3,4.7,'Damp patches')
            val=u.smooth(wear,.318,.648,.371,.737,'Soaked canvas')
            u.put(bs,'Base Color',u.mix(1.,back('Base Color'),val,'Rain and grime','MULTIPLY'))
            u.put(bs,'Roughness',.674)
            u.put(bs,'Specular IOR Level',.19)
        if skin:
            # Pin scale, short scratches and broken dust to the undeformed
            # dermis. Low frequencies read across the moving silhouette.
            rest=u.attr(H.REST)
            height=u.noise(rest,53.7,4.6,'Wet striations')
            salt=u.noise(rest,127.,2.8,'Crushed lime')
            cells=u.noise(rest,13.4,4.34,'Partly washed away')
            ridge=u.attr('TW / raised','Fac')
            dry=u.smooth(u.add(cells,u.mul(.377,salt)),.721,.93,.0,.179,'Dry fingertips')
            smudge=u.smooth(u.add(height,u.mul(.312,cells)),.456,.79,.662,1.143,'Mud between tendons')
            tone=u.mix(1.,back('Base Color'),smudge,'Interrupted sheen','MULTIPLY')
            u.put(bs,'Base Color',u.mix(dry,tone,(.162,.157,.131,1.),'Ground-in mortar'))
            height=u.add(height,u.add(u.mul(ridge,.316),u.mul(salt,.511)))
            bumps=u.node('Bump','Stone fragments and pores')
            u.put(bumps,'Strength',.498);u.put(bumps,'Distance',.00532)
            u.put(bumps,'Height',height)
            if bs.inputs['Normal'].is_linked:u.put(bumps,'Normal',back('Normal'))
            for slot in ('Normal','Coat Normal'):u.put(bs,slot,bumps.outputs['Normal'])
            u.put(bs,'Roughness',u.add(u.mul(.716,back('Roughness')),u.mul(.366,dry)))
            u.put(bs,'Coat Roughness',.241)
            u.put(bs,'Coat Weight',u.mul(1.283,back('Coat Weight')))
        if visor:
            tint('Base Color',(.299,.332,.337));tint('Emission Color',(.27,.306,.337))
            u.put(bs,'Coat Weight',.046);u.put(bs,'Specular IOR Level',.097)
        if body:
            tint('Base Color',(1.043,1.074,1.253))
            u.put(bs,'Roughness',u.mul(.852,back('Roughness')))
        if stone:tint('Base Color',(1.089,1.027,.971))
        if hair:tint('Base Color',(.647,.706,.727))
        for i,n in enumerate(u.created):n.location=(bs.location.x-278.-192.*(i//2),bs.location.y-1063.-279.*(i%2))

def sleeve(sc,bank,out):
    """The collapsed gripper sits back over the radius. Keep the same
    receiver, pistons, panel and hinges. Move the complete assembly with
    its original local control so that the finger fan can open past the rim."""
    gx=next((o for o in sc.objects if o.name.startswith('GX | CONTROL')),None)
    if not gx or not gx.parent or not bank(gx).ok:
        out['preserved'].append('original carrier mounting');return
    t=bank(gx)
    out['GX']={'parent':gx.parent.name,'start':list(t.read('location',2028,gx.location))}
    # X is the rail axis on this receiver. The shoulder-facing stop holds
    # until the purchase tears out. The jaw starts to reset in free fall.
    for f in range(2028,2188):
        ready=ease(f,2111,2138)
        recoil=beat(f,2050,2057,2059,2065)
        t.push('location',f,(-.107+.017*ready-.005*recoil,.0,.0046),gx.location)
        t.push('scale',f,(.818,.877,.877),gx.scale)
        for k,v in [('deploy',.049+.091*ready),('grip',.055),('jaw',.788-.203*ready),
                    ('panel',.133+.074*ready),('charge',.006)]:
            if k in gx:t.push('["'+k+'"]',f,(v,),(gx[k],))

def terminal(col,bank,cast,out,site,mat,shot,seq,a,b):
    """Spun wall adhesion. A frayed edge splays over several contacts
    while the first six inches of load still follow the main cable."""
    bone,knot,peg,width=site
    name='Ledge / wall adhesive %02d · %02d'%(shot,seq)
    cr=bpy.data.curves.new(name,'CURVE');cr.dimensions='3D'
    cr.resolution_u=1;cr.bevel_depth=width*.232;cr.bevel_resolution=0
    cr.materials.append(mat);ob=bpy.data.objects.new(name,cr);col.objects.link(ob)
    T=M.Tracks(cr,a,b,set())
    rng=Random(shot*117+seq);u=rng.uniform
    size=.133 if shot==42 else .243
    reach=.097 if shot==42 else .128
    margins=[]
    for j in range(8):
        ang=(j+.096*sin(3.1*j))*math.tau/8.
        margins.append(V((cos(ang)*u(.641,1.21)*size,-.047,sin(ang)*u(.87,1.32)*size)))
    def wire(nodes):
        spline=cr.splines.new('POLY');spline.points.add(len(nodes)-1)
        row=[]
        for p,(index,fac) in zip(spline.points,nodes):
            p.co=(*peg,1.)
            p.radius=u(.36,.982)
            row.append((p,p.path_from_id('co'),index,fac))
        return row
    pts=[]
    for j in range(8):
        pts.extend(wire([(j,v) for v in (.0,.44,.72,1.)]))
        pts.extend(wire([(j,.71),((j+1)%8,.53),((j+2)%8,.79)]))
    for f in range(a,b+1):
        h=cast[1].pose(f)
        start=socket(h,bone,knot)
        release=ease(f,2108.+seq,2114.+seq)
        tip=V(peg)+release*V((.017,-.625,-1.681))
        root=tip.lerp(start,reach)
        root.z-=(.011+.031*beat(f,2039,2046,2049,2054)+.31*release)*sin(math.pi*reach)
        for p,path,j,v in pts:
            area=1.-.38*release
            q=root.lerp(tip+margins[j]*area,v)
            q.z-=.089*size*sin(math.pi*v)*(.7+.27*sin(f*.43+j))
            T.push(path,f,(*q,1.),p.co)
    out['wire_keys'][shot]+=T.commit()

def voice(sc,rig,bank,out):
    """The mandible drops after the head turns. Use the same physical throat
    and paired arches as the corridor rig, with a separate action for this cut.
    Keep the new cut's facial paint and wet finish intact."""
    cast={}
    for o in sc.objects:
        if o.type!='MESH' or o.parent!=rig:continue
        tag=H._inspect(o,False,False)
        if tag and tag[0]=='live':cast[tag[1]]=o
    out['cast']=list(cast)
    if 'head' not in cast:return
    # Opening, lid pinch and corrugator do not reach their maxima together.
    beats=[(2028,.172,.267,.798),(2031,.28,.21,.944),(2035,.444,.208,.933),
      (2038,.388,.299,.89),(2042,.177,.23,.806),(2046,.126,.19,.834),
      (2050,.204,.324,.933),(2053,.315,.578,.98),(2055,.696,.296,.967),
      (2057,.97,.178,.931),(2058,.945,.198,.952),(2060,.812,.26,.974),
      (2062,.533,.56,.984),(2065,.167,.241,.898),(2067,.184,.253,.863),
      (2075,.28,.172,.901),(2084,.167,.34,.788),(2092,.233,.31,.831),
      (2102,.221,.318,.951),(2108,.497,.16,.822),(2112,.882,.145,.92),
      (2120,.51,.146,.76),(2124,.447,.199,.713),(2187,.452,.174,.679)]
    samples=[(f,*spline(f,beats)) for f in range(2028,2188)]
    jaw=[(f,j) for f,j,*_ in samples]
    for tag,o in cast.items():
        keys=o.data.shape_keys
        if not keys:continue
        for k in keys.key_blocks:
            i={'Jaw':1,'Lids':2,'Brow':3}.get(k.name.split(' ')[0])
            if i is not None:
                path=k.path_from_id('value')
                for r in samples:bank(keys).push(path,r[0],(min(k.slider_max,max(k.slider_min,r[i])),),(k.value,))
    try:import roar as throat
    except ImportError:
        out['preserved'].append('existing oral space');return
    for label,n in [('lip',2020),('teeth',3200),('cavity',1770)]:
        if label not in cast or len(cast[label].data.vertices)!=n:
            out['preserved'].append(label+' topology');return
    # Open the forward cap only, retaining the side rings and rear closure.
    import bmesh
    me=cast['cavity'].data
    shell=bmesh.new()
    try:
        shell.from_mesh(me);shell.verts.index_update()
        cap=[p for p in shell.faces if all(v.index<118 for v in p.verts)]
        if len(cap)==116:
            bmesh.ops.delete(shell,geom=cap,context='FACES_ONLY')
            shell.to_mesh(me);me.update()
        out['uncapped']=len(cap)
    finally:shell.free()
    notes=dict(shape_counts=Counter(),largest_delta_mm=0.,oral_meshes=[])
    for label in ('head','beard','fold','lip','teeth','cavity'):
        if label not in cast:continue
        o=cast[label];v=H._basis(o.data)
        if label in ('head','beard','fold'):
            d=throat._jaw_sculpt(v)-throat._deltas(o,v)
        else:
            model={'lip':throat._lip_mesh,'teeth':throat._dental_mesh,'cavity':throat._mouth_wall}[label]
            d=model(v)-v-throat._deltas(o,v,('Jaw','H2 / 11','H2 / 21'))
        throat._path_key(o,throat.JAW,d,bank,jaw,notes,.194)
        if label=='teeth':throat._tooth_paint(o,v)
        if label=='cavity':
            ramp=np.repeat(np.linspace(1.,.0,15),118)
            throat._point_tint(o,H.COLOUR,H.mix(H.col(len(v),(.0011,.00051,.00044)),(.022,.0056,.0041),H.gate(ramp,.71,1.)))
    throat._oral_unit(cast['head'],rig,bank,jaw,notes)
    out['voice']=notes

def stone_dust(sc,out):
    """Broken powder on the ridges of the extensor sheaths, not over the
    lower eyelids. Tissue-space graining stays registered through the pull."""
    for o in sc.objects:
        if o.type!='MESH':continue
        tag=H._inspect(o,False,False)
        if not tag or tag[0]!='live' or tag[1] not in ('body','hand','head','nail'):continue
        p=SimpleNamespace(o=o,n=len(o.data.vertices))
        c=read(p,H.COLOUR)
        if c is None:continue
        v=H._basis(o.data);x,y,z=v.T
        label=tag[1]
        g=H.g;gate=H.gate
        coarse=H._field(x,y,z,.093,431);grain=H._field(x,y,z,.026,597)
        dust=H.sat((coarse+.43*grain-.06)*1.37)
        if label=='head':
            mask=.43*gate(abs(x),.074,.124)
        elif label=='body':
            mask=gate(abs(x),.284,.533)*gate(z,1.244,1.629)
        else:mask=np.ones_like(x)
        dry=mask*dust
        c=H.mul(c,1.+mask*(.153*coarse+.098*grain))
        c=H.mix(c,(.196,.238,.184),.139*dry)
        write(p,H.COLOUR,c*np.array((.898,.925,.858),'f'))
        oil=read(p,H.SHEEN);bump=read(p,H.RELIEF)
        if oil is not None:write(p,H.SHEEN,oil*(.965+.19*mask-.357*dry))
        if bump is not None:write(p,H.RELIEF,bump+.22*dry+.053*mask*grain)
        out.setdefault('grain',[]).append(o.name)


# Camera rehearsal marks (480-wide dailies). The forward wrist is bolted
# to the same stone throughout; move the dolly rather than sliding the palm.
# frame | wrist | elbow | shoulder | skull | yaw, pitch, bank
HEAVY=[
 (2028,344,145,253,173,196,137,266,71,151, 14,-6),
 (2031,344,143,244,166,179,131,229,61,145,  2,-3),
 (2034,343,143,239,163,179,122,211,54,143, -6,-3),
 (2036,342,145,239,162,181,122,207,53,143,-10, 0),
 (2040,341,146,252,166,211,125,242,56,153, -4, 1),
 (2043,339,149,257,171,217,129,266,66,157,  8,-2),
 (2046,335,152,251,177,221,132,282,91,159, 24,-7),
 (2049,328,151,244,179,218,143,265,91,147, 22,-7),
 (2052,325,149,242,178,196,145,222,73,130,  6,-7),
 (2054,327,147,240,175,178,140,189,62,127,-19,-6),
 (2056,329,145,240,168,166,137,171,59,132,-39,-7),
 (2058,332,143,242,166,171,138,175,57,143,-41,-5),
 (2060,333,143,242,166,172,135,186,55,151,-29,-4),
 (2063,339,147,247,165,193,129,233,64,150,  3,-1),
 (2066,341,145,253,164,220,122,278,75,142, 14, 1)]
# frame | mask | hips | loaded glove | knee | boot | chin, turn
RED=[
 (2028,182,47,117,112,153,78,123,126,155,214,22,145),
 (2031,148,43, 95,115,115,82,108,139,149,213,24,147),
 (2034,119,34, 80,121,108,89,102,145,143,212,18,149),
 (2036,105,34, 75,125,107,94, 99,143,139,210,16,151),
 (2040,131,42,103,139,151,98,121,155,154,218,15,151),
 (2043,156,47,108,142,158,96,128,156,154,215,25,150),
 (2046,166,58,110,141,165,94,136,139,149,204,29,149),
 (2049,160,55,109,137,158,91,137,132,143,195,34,148),
 (2052,165,47,108,127,149,90,134,124,137,186,34,148),
 (2054,148,45, 95,124,116,89,121,122,124,184,33,149),
 (2056,129,38, 79,122, 96,89,106,119,110,184,31,150),
 (2058,123,35, 77,118, 94,92,104,118,109,184,31,150),
 (2060,123,31, 79,115,101,88,104,117,110,182,26,147),
 (2063,152,29,100,112,145,75,129,110,135,174,24,145),
 (2066,180,30,121,119,170,71,164,104,168,163,26,140)]

def px(c,p):
    a=c.uv(p)
    return (a.x*.5,a.y*.5,a.z)

def center(c,p,x,y):
    u,v,d=px(c,p)
    return c.back(2.*(x-u),2.*(y-v),d)

def rollarm(p,c,sd,leg,tip,x,y,depth,w=1.,bias=1.,rebuild=False):
    """Pick the nearest elbow or knee on a physical hinge circle. The depth
    preference resolves the two equivalent lateral silhouettes at full reach."""
    a,b,k=M.chain(sd,leg)
    root=p.at(a)
    l=(p.at(b)-root).length;m=(p.at(k)-p.at(b)).length
    axis=unit(tip-root)
    length=min(l+m-.0005,max((tip-root).length,abs(l-m)+.007))
    dist=(l*l-m*m+length*length)*.5/length
    high=sqrt(max(0.,l*l-dist*dist))
    hub=root+axis*dist
    up=planar(c.q@Z,axis);side=axis.cross(up)
    def loss(a):
        pos=hub+(cos(a)*up+sin(a)*side)*high
        u,v,z=px(c,pos)
        err=(u-x)**2+(v-y)**2+bias*((z-depth)*c.l*480./(z*c.width))**2
        return err
    ang=min((i*math.tau/44 for i in range(44)),key=loss)
    for step in (.063,.029,.013,.006,.003):
        ang=min((ang-step,ang,ang+step),key=loss)
    # Choose the same IK branch across the snap. A screen-normal 
    # projection goes singular when the wrist passes the shoulder;
    # parallel-transport the previous bend plane through that interval.
    if not hasattr(p.r,'bend_history'):p.r.bend_history={}
    curve=p.r.bend_history
    previous=curve.get((sd,leg))
    if previous and previous[0]+1==p.f:
        former=planar(previous[1],axis)
        phi=math.atan2(former.dot(side),former.dot(up))
        turn=math.atan2(sin(ang-phi),cos(ang-phi))
        ang=phi+max(-.574,min(.574,turn))
    bend=cos(ang)*up+sin(ang)*side
    curve[sd,leg]=(p.f,bend)
    pole=hub+bend
    p.ik(sd,leg,tip,pole,w,rebuild=rebuild,keep_tip=True)

def bearer(h,c):
    f=c.f
    wx,wy,ex,ey,ax,ay,hx,hy,yaw,pitch,tilt=spline(f,HEAVY)
    locks={k:(h.at(k),h.rot(k)) for k in ('Hand.R','Hand.L','Foot.R','Foot.L')}
    old={b:h.at(b) for b in ('Forearm.R','Forearm.L','Shin.R','Shin.L')}
    # Camera is slightly over the lip. The right hand is the one fixed point.
    grip=locks['Hand.R'][0]
    delta=limit(center(c,grip,wx,wy),.218)
    c.write(p=c.p-delta*.928)
    open_up=beat(f,2050,2056,2059,2064)
    yaw-=17.*open_up
    pitch+=15.*open_up
    h.rotate('Neck',R(yaw+8.,.33*pitch,tilt*.39),.71)
    h.rotate('Head',R(yaw,pitch,tilt),.972)
    def travel():
        neck=center(c,h.skull(),hx,hy-4.6*open_up)
        cap=center(c,h.at('UpperArm.R'),ax,ay)
        return limit(.826*neck+.174*cap,.225)
    h.move(travel())
    clav=h.at('Clavicle.R')
    sca=h.at('UpperArm.R')
    wish=limit(center(c,sca,ax-8.-6.*open_up,ay-6.),.215)
    h.rotate('Clavicle.R',align(sca-clav,sca-clav+wish)@h.rot('Clavicle.R'),.91)
    grip=grip+V((.073,-.048,-.025))
    far,spin=locks['Hand.L']
    locks['Hand.L']=(far+V((-.224,.021,-.246)),spin)
    locks['Hand.R']=(grip,locks['Hand.R'][1])
    # A slight reach of the shoulder unweights the opposite side. Protect
    # both attachment lengths, revisiting the close wrist last.
    for sd in (1,-1):
        a,b,k=M.chain(sd,False)
        arm=(h.at(a)-h.at(b)).length+(h.at(b)-h.at(k)).length
        diff=locks[k][0]-h.at(a)
        h.move(unit(diff)*max(0.,diff.length-arm+.003))
    for sd in (-1,1):
        a,b,k=M.chain(sd,False)
        tip,spin=locks[k]
        if sd==-1:
            rollarm(h,c,sd,False,tip,ex-4.,ey+2.,px(c,grip)[2]-.184,1.,.493)
        else:
            h.ik(sd,False,tip,old[b]+V((-.035,.082,-.122)),keep_tip=True)
        h.rotate(k,spin)
        a,b,k=M.chain(sd,True)
        h.ik(sd,True,locks[k][0],old[b],keep_tip=True)
    h.wrist(-1,V((.938,.319,.076)),V((.167,-.932,.083)))
    h.fingers(-1,(.205,.233,.275,.306,.451),.92)
    for j,digit in enumerate(('Index','Middle','Ring','Little')):
        root=digit+'.01.R'
        start=h.at(root)
        axis=h.end(digit+'.03.R')-start
        to_wall=min(.988*axis.length,max(-.988*axis.length,-.131-start.y))
        direction=planar(axis,Y)*sqrt(max(.0,axis.length**2-to_wall**2))+Y*to_wall
        h.rotate(root,align(axis,direction)@h.rot(root))
    return (grip-h.at('Hand.R')).length

def bend(s,c,mask,hip,look,turn):
    """Fit a hunched spine without scaling. Conserve the optical depth of
    the head and constrain the pelvis to the outside of the carrier's ribcage."""
    u,v=mask;hx,hy=hip
    f=c.f
    if f<2067:
        yaw,pitch=spline(f,[(2028,130,37),(2034,118,36),(2040,113,28),
          (2046,139,42),(2052,145,47),(2058,127,44),(2066,136,38)])
    else:
        yaw,pitch=135.,34.
    old=s.skull().copy();dst=old+limit(center(c,old,u,v),.317 if f<2067 else .968)
    head=R(turn,look,-4.5+4.*sin((f-2030)*.266))
    def pose(yaw,pitch):
        # A forward-rolled thorax carries most of the load. The pelvis
        # rotates less than the shoulders, making a seated, not standing, bend.
        s.body(None,R(yaw-8.,pitch-17.,-4.),R(yaw+5.,pitch+13.,3.),head)
        s.move(dst-s.skull())
        a,b,d=px(c,s.at('Pelvis'))
        return V((a-hx,b-hy))
    for _ in range(4):
        r=pose(yaw,pitch)
        dy=pose(yaw+1.,pitch)-r;dp=pose(yaw,pitch+1.)-r
        # Levenberg regularization keeps the shoulder from twisting to
        # compensate for the perspective of a very close knee.
        A=dy.dot(dy)+.099;B=dp.dot(dp)+.117;C=dp.dot(dy)
        U=-dy.dot(r);W=-dp.dot(r);det=A*B-C*C
        yaw+=max(-7.,min(7.,(U*B-W*C)/det))
        pitch+=max(-7.,min(7.,(W*A-U*C)/det))
        yaw=max(105.,min(158.,yaw));pitch=max(19.,min(59.,pitch))
    pose(yaw,pitch)

def red(s,h,c):
    f=c.f
    u,v,hx,hy,gx,gy,kx,ky,tx,ty,look,turn=spline(f,RED)
    bend(s,c,(u,v),(hx,hy),look,turn)
    # The sole presses into the side of the lat. The right knee clears the
    # armoured cuff and lifts during the second slam, not after the cut.
    hip=s.at('Thigh.R')
    heel=socket(h,'Spine',(-.363,.335,1.709))
    heel+=V((.073,-.052,.012))
    d=px(c,hip)[2]-.31-.202*beat(f,2048,2056,2060,2065)
    heel+=c.q@Z*(px(c,heel)[2]-d)
    heel+=limit(center(c,heel,tx+1.,ty-2.),.53)
    z=px(c,hip)[2]
    rollarm(s,c,-1,True,heel,kx,ky,z-.387,1.,.186,True)
    boot='Foot.R'
    s.rotate(boot,align(s.end(boot)-s.at(boot),V((-.382,.846,.127)))@s.rot(boot))
    high=beat(f,2034,2042,2052,2056)
    heel=socket(h,'Spine',(.281,.322,1.671+.163*high))
    s.ik(1,True,heel,s.at('Thigh.L')+V((-.51,.461,.294)),rebuild=True,keep_tip=True)
    boot='Foot.L'
    s.rotate(boot,align(s.end(boot)-s.at(boot),V((.091,.78,-.435)))@s.rot(boot))
    # Fingers brace the far shoulder, the metal wrist swings below the
    # shoulder then drives forward. An elbow above the eyes reads as a salute.
    shoulder=socket(h,'Chest',(.146,.259,2.284))
    s.ik(1,False,shoulder+V((-.018,-.052,.064)),s.at('UpperArm.L')+c.q@V((.087,-.506,-.178)),rebuild=True)
    s.wrist(1,V((-.06,.618,-.771)),V((-.317,-.711,.461)))
    s.fingers(1,(.202,.29,.313,.356,.41),4.3)
    arm=s.at('UpperArm.R')
    side=beat(f,2049,2055,2060,2065)
    # GX travels with the hand; no change to the mechanical mount.
    wrist=arm+c.q@V((.143,-.27,.255+.084*side))
    wrist+=limit(center(c,wrist,gx+7.,gy+3.),.414)
    rollarm(s,c,-1,False,wrist,gx-24.,gy-11.,px(c,arm)[2]-.079,1.,.436,True)
    direction=c.q@V((.893,-.117-.272*side,.357-.179*side))
    s.wrist(-1,direction,c.q@V((-.241,.882,.471)))
    s.fingers(-1,(.088,.131,.154,.184,.32),8.73)
    focus=.423*px(c,h.skull())[2]+.317*px(c,s.skull())[2]+.26*px(c,h.at('Hand.R'))[2]-.059
    c.d.push('dof.focus_distance',f,(focus,),(c.ob.data.dof.focus_distance,))
    c.ob.data.dof.aperture_fstop=5.27

def midair(c,s,h):
    f=c.f
    if f<=2113:
        w=1.-ease(f,2107,2113)
        if w<=0:return
        # Tuck the raised knee under the failing ledge. Keep the ankle
        # hinge back; the tips of the toes meet the broken reveal.
        step=beat(f,2074,2081,2086,2095)
        hold={sd:h.at('Hand'+suf(sd)) for sd in (-1,1)}
        h.move(c.back(-19.,-7.,px(c,h.at('Pelvis'))[2])*w)
        for sd in (-1,1):
            elbow=h.at('Forearm'+suf(sd))
            h.ik(sd,False,hold[sd],elbow,keep_tip=True)
        # Replant both soles on the projecting stone trim. Pull the
        # raised knee towards the chest with the ankle just below.
        h.ik(-1,True,V((.064,-.531,.812-.127*step)),
              h.at('Thigh.R')+V((.728,-.583,1.212)),.972*w,rebuild=True,keep_tip=True)
        h.ik(1,True,V((-.66,-.421,-.036-.072*step)),
              h.at('Thigh.L')+V((-.559,.224,-.382)),.96*w,rebuild=True,keep_tip=True)
        for sd in (-1,1):
            ft='Foot'+suf(sd)
            h.rotate(ft,align(h.end(ft)-h.at(ft),V((-.082,.971,.047)))@h.rot(ft),.942*w)
        h.rotate('Neck',h.rot('Neck')@R(8.,13.8,-1.4),w)
        h.rotate('Head',h.rot('Head')@R(3.,6.9,3.8),w)
        # Keep original body-space channels to ease back into the airborne stunt.
        before={b:s.local(b).copy() for b in s.r.rest}
        root=s.at('Pelvis')
        u,v,hx,hy,gx,gy=spline(f,[(2067,151,54,138,76,160,65),
            (2074,139,54,126,78,151,60),(2082,128,55,118,78,143,58),
            (2091,119,55,112,82,139,58),(2100,121,55,116,80,143,61),
            (2106,125,54,117,82,146,57),(2113,112,52,109,88,134,62)])
        bend(s,c,(u+3.,v),(hx+7.,hy-3.),13.-17.*step,134.-15.*step)
        s.move(limit(center(c,s.at('Pelvis'),hx+4.,hy+6.),.189))
        for sd in (-1,1):
            foot=socket(h,'Spine',(-.331 if sd<0 else .312,.342,1.743 if sd<0 else 1.498))
            if sd<0:
                z=px(c,s.at('Thigh.R'))[2]
                foot+=c.q@Z*(px(c,foot)[2]-z+.393)
                foot+=limit(center(c,foot,hx+12.5,hy+13.5),.54)
                rollarm(s,c,-1,True,foot,hx+18.,hy-7.,z-.245,1.,.476,True)
            else:
                z=px(c,s.at('Thigh.L'))[2]
                foot+=c.q@Z*(px(c,foot)[2]-z-.224)
                foot+=limit(center(c,foot,hx+10.,hy+25.),.52)
                rollarm(s,c,1,True,foot,hx+16.,hy+6.,z+.067,1.,.237,True)
            limb='Foot'+suf(sd)
            s.rotate(limb,align(s.end(limb)-s.at(limb),c.q@V((.923,.087 if sd<0 else -.47,-.18 if sd<0 else -.458)))@s.rot(limb))
            contact=socket(h,'Chest',(.178*sd,.216,2.333))
            if sd<0:
                contact+=limit(center(c,contact,gx,gy),.314)
                s.ik(sd,False,contact,s.at('UpperArm.R')+V((.378,-.127,-.091)),rebuild=True)
                s.wrist(sd,V((-.152,.839,-.307)),V((.719,-.173,.644)))
            else:
                s.ik(sd,False,contact,s.at('UpperArm.L')+V((-.347,.23,-.098)),rebuild=True)
                s.wrist(sd,V((.18,.803,-.601)),V((-.198,-.512,.817)))
        if w<1.:
            placement=s.at('Pelvis').copy()
            for b,q in before.items():
                if b in s.dirty:s.setq(b,q.slerp(s.local(b),w))
            s.move(root.lerp(placement,w)-s.at('Pelvis'))
    else:
        a,b=spline(f,[(2113,118,116),(2117,89,115),(2120,81,123),(2123,96,129)])
        w=ease(f,2113,2117)
        h.move(c.q@V((.397,-.194,-.193))*ease(f,2117,2123))
        h.move(limit(center(c,h.at('Pelvis'),a+3.,b+1.),.774)*w)
        swing=beat(f,2113,2117,2118,2123)
        h.rotate('Chest',c.q@Quaternion(Z,radians(21.*swing+11.*w))@c.q.inverted()@h.rot('Chest'))
        for sd in (-1,1):
            root=h.at('UpperArm'+suf(sd))
            h.ik(sd,False,root+c.q@V((.349,.466,-.243*sd)),root+c.q@V((-.184,.317,.442*sd)),.837*w,rebuild=True)
        s.move(c.q@V((.017,-.309,.013))*w)

def fall(c,s,h):
    f=c.f
    # Long lens: the leading arm reaches back to the wall as the feet
    # curl up through the spin. Shift the pair clear of the forward dust.
    u,v,ux,uy=spline(f,[(2124,298,111,289,113),(2132,291,111,280,118),
          (2145,268,129,257,148),(2161,250,151,236,176),
          (2178,239,178,228,211),(2187,235,185,224,225)])
    for p,x,y in ((h,u,v),(s,ux,uy)):
        origin=p.at('Pelvis').lerp(p.at('Chest'),.47)
        p.move(limit(center(c,origin,x,y),7.218 if p is h else 2.046))
    free=ease(f,2126,2144)
    plane=h.rot('Pelvis')
    spin=align(plane@Z,c.q@V((-.798,-.497,.214)))@plane
    h.rotate('Pelvis',spin,.894*free)
    # The falling stunt double somersaults only once in this cut. Keep the
    # arms trailing towards the feet, without a second full cartwheel.
    base=h.rot('Chest')
    up=unit(c.q@V((-.812,-.429,.153)))
    compact=align(base@Z,up)@base
    h.rotate('Chest',compact,.921*free)
    h.rotate('Neck',compact,.856*free)
    h.rotate('Head',compact@R(8.,19.,0.),.813*free)
    w=.949*free
    for sd in (-1,1):
        root=h.at('UpperArm'+suf(sd))
        toward=c.q@V((.787,.224+.063*sd,.183*sd))
        h.ik(sd,False,root+toward,root+c.q@V((.358,.059,.57*sd)),w,rebuild=True)
        leg=h.at('Thigh'+suf(sd))
        h.ik(sd,True,leg+c.q@V((1.059,.471+.041*sd,-.247*sd)),
            leg+c.q@V((.703,.48,-.554*sd)),.94*free,rebuild=True,keep_tip=True)
    lean=align(s.rot('Pelvis')@Z,c.q@V((.758,.521,-.227)))@s.rot('Pelvis')
    s.rotate('Pelvis',lean,.707*free)
    s.rotate('Chest',lean,.673*free)
    for sd in (-1,1):
        knee=s.at('Thigh'+suf(sd))
        s.ik(sd,True,knee+c.q@V((-.69,-.291-.083*sd,.194*sd)),
             knee+c.q@V((-.337,-.168,.271*sd)),.741*free,rebuild=True,keep_tip=True)
        root=s.at('UpperArm'+suf(sd))
        s.ik(sd,False,root+c.q@V((.397,-.184+.25*sd,.28*sd)),
             root+c.q@V((.048,.5,.3*sd)),.62*free,rebuild=True)

def ties(p):
    return [p.end('Hand.R'),socket(p,'Chest',(0.,.277,2.224)),p.at('Foot.R'),
            p.at('Pelvis'),socket(p,'Chest',(.456,.128,1.958)),
            socket(p,'Chest',(.456,.128,1.958)),p.at('Foot.R')]

def rigging(col,shot,marks,out):
    """Re-tension the silk from its hardpoints. Bank one parameter per
    physical spline point so that the original broken block can pull away."""
    total=0
    for obj in list(col.objects):
        if obj.type!='CURVE' or not ' '.join(obj.name.lower().split()).startswith('tension / '):continue
        try:i=int(obj.name.rsplit('–',1)[1].split('.')[0].strip())
        except (IndexError,ValueError):continue
        if i not in range(21):continue
        m=obj.data
        if len(m.splines)!=1 or m.splines[0].type!='POLY':continue
        pts=m.splines[0].points
        t=M.Tracks(m,min(marks),max(marks),set())
        if not t.ok or len(pts)<2:continue
        paths=[p.path_from_id('co') for p in pts]
        m.bevel_resolution=max(1,m.bevel_resolution)
        k=i//3
        # Do not put multiple heavy strands across both eyes. The distant
        # lashings were whipped off the terminal stone at the start of the fall.
        if shot==42:
            m.bevel_depth*=(.301 if k==1 else .643 if k in (0,4,5) else .931)
        else:m.bevel_depth*=.601
        for f,(before,after) in marks.items():
            move=after[k]-before[k]
            for n,(path,pt) in enumerate(zip(paths,pts)):
                u=n/(len(pts)-1)
                value=t.read(path,f,pt.co)
                pos=V(value[:3])+move*(1.-u)
                if shot==42 and k in (4,5):
                    pos.z-=sin(math.pi*u)*(.154 if k==4 else .327)
                t.push(path,f,(*pos,value[3]),pt.co)
        total+=t.commit()
    out['wire_keys'][shot]=total

def settle(p,shot,first,out):
    """Transport roll about the solved limb direction. Bending and the
    complete endpoint pose are kept; reject branch jumps due to antipodal
    twist in the IK solution, especially at near-maximum extension."""
    if p.f==first or not hasattr(p.r,'last_fk'):p.r.last_fk={}
    prev=p.r.last_fk
    def count():
        slot=out.setdefault('twist_relief',{})
        slot[shot]=slot.get(shot,0)+1
    # Once the ties are gone there is no hard contact. Limit rotation
    # in the free-fall chain from trunk out to fingertips. Avoid the
    # antipodal shortest-arc flip through the inversion.
    if p.f>=2112:
        for bone in ('Pelvis','Spine','Chest','Neck','Head',
                     'UpperArm.R','Forearm.R','Hand.R','UpperArm.L','Forearm.L','Hand.L',
                     'Thigh.R','Shin.R','Foot.R','Thigh.L','Shin.L','Foot.L'):
            q=p.rot(bone).normalized()
            old=prev.get(('air',bone))
            if old:
                angle=2.*math.acos(min(1.,abs(q.dot(old))))
                cap=radians(34. if shot==43 else 23.)
                if angle>cap:
                    q=old.slerp(q,cap/angle)
                    p.rotate(bone,q)
                    count()
            prev['air',bone]=q.copy()
        if p.f>2112:return
    if shot!=42 or p.r.giant:return
    for sd in (-1,):
        for leg in (False,):
            a,b,c=M.chain(sd,leg)
            for bone,tip in ((a,b),(b,c)):
                old=prev.get(bone)
                current=p.rot(bone).normalized()
                axis=unit(p.at(tip)-p.at(bone))
                if old:
                    q0,d=old
                    prediction=align(d,axis)@q0
                    turn=current@prediction.inverted()
                    angle=2.*math.atan2(turn.x*axis.x+turn.y*axis.y+turn.z*axis.z,turn.w)
                    angle=math.atan2(sin(angle),cos(angle))
                    cap=radians(23. if shot==42 or p.f<2108 else 34.)
                    if abs(angle)>cap:
                        # Restore the child in world coordinates; any
                        # knuckle or shoe anchor above it remains planted.
                        child=p.rot(tip)
                        before=p.at(tip)
                        solution=Quaternion(axis,math.copysign(cap,angle))@prediction
                        p.rotate(bone,solution)
                        if (before-p.at(tip)).length>.00012:p.rotate(bone,current)
                        else:
                            count()
                            current=solution.normalized()
                        p.rotate(tip,child)
                prev[bone]=(current,axis)

def record(sc,col,bank,cast,out):
    watch={2028,2034,2040,2046,2052,2058,2066,2067,2080,2100,2117,2123,2124,2145,2161,2178,2187}
    maximum=0.
    prev={};out['travel_mm']={}
    for j,a,b in CUTS:
        sc.frame_set(a);bpy.context.view_layer.update();ob=sc.camera
        out['lenses'][j]=ob.name
        peak=out.setdefault('angular_steps',{}).setdefault(j,{})
        rotation={}
        ties_at={}
        for f in range(a,b+1):
            cam=M.Camera(ob,bank(ob),bank(ob.data),f)
            s,h=cast[0].pose(f),cast[1].pose(f)
            if j==42:
                before=ties(h)
                maximum=max(maximum,bearer(h,cam))
                red(s,h,cam)
            if j==43:
                before=ties(h)
                x,y=spline(f,[(2067,14.,6.),(2076,4.,3.),(2085,2.,2.),(2099,3.,4.),
                                (2107,2.,2.),(2114,1.,1.),(2123,0.,0.)])
                cam.sx-=x/480.;cam.sy+=y/480.
                cam.d.push('shift_x',f,(cam.sx,),(ob.data.shift_x,))
                cam.d.push('shift_y',f,(cam.sy,),(ob.data.shift_y,))
                midair(cam,s,h)
            if j==44:
                ob.data.clip_end=max(14600.,ob.data.clip_end)
                fall(cam,s,h)
            for p in (s,h):settle(p,j,a,out)
            if j<44:ties_at[f]=(before,ties(h))
            if j==42:
                # QA on the actual joint deltas as opposed to key counts.
                for who,p in [('rider',s),('carrier',h)]:
                    for name in ('Forearm.R','Hand.R','Shin.R','Foot.R','Head'):
                        key=who+' '+name
                        point=p.at(name)
                        if key in prev:
                            delta=(point-prev[key]).length*1000.
                            if delta>out['travel_mm'].get(key,[0])[0]:
                                out['travel_mm'][key]=[round(delta,2),f]
                        prev[key]=point.copy()
            for who,p in [('rider',s),('carrier',h)]:
                for name in ('Pelvis','Chest','Head','UpperArm.R','Forearm.R','Shin.R','Hand.R'):
                    key=who+' '+name
                    q=p.rot(name).normalized()
                    if key in rotation:
                        turn=math.degrees(2.*math.acos(min(1.,abs(rotation[key].dot(q)))))
                        if turn>peak.get(key,[0])[0]:peak[key]=[round(turn,2),f]
                    rotation[key]=q
            if f in watch:
                def P(v):
                    if cam.uv(v) is None:return None
                    return [round(float(x),2) for x in px(cam,v)]
                out['marks'][f]=[P(v) for v in (
                    s.skull(),s.at('Pelvis'),s.at('Shin.R'),s.at('Foot.R'),s.at('Forearm.R'),
                    s.at('Hand.R'),h.skull(),h.at('UpperArm.R'),h.at('Forearm.R'),
                    h.at('Hand.R'),h.end('Index.03.R'),h.at('Pelvis'))]
            for p in (s,h):
                if p.dirty:p.write()
        if ties_at:rigging(col[j],j,ties_at,out)
    out['right_wrist_mm']=round(maximum*1000,4)

def breathed(col,j,out):
    """Air ejected from failing anchors. The five successive fracture
    fronts are separate closed volumes in the same space as the masonry."""
    from lightbook import opower
    import bmesh
    near=j==43
    mats=[m for m in bpy.data.materials if 'Billow '+str(j) in m.name and m.use_nodes]
    if not mats:return
    source=next((m for m in mats if 'Slate' in m.name),mats[0])
    cloud=source.copy();cloud.name='Ledge / shattering limestone • '+str(j)
    for n in cloud.node_tree.nodes:
        if n.bl_idname=='ShaderNodeVolumePrincipled':
            n.inputs['Color'].default_value=(.119,.141,.156,1.) if near else (.193,.17,.149,1.)
            n.inputs['Anisotropy'].default_value=.221
        if n.type=='TEX_NOISE':
            n.inputs['Detail'].default_value=4.15
            n.inputs['Roughness'].default_value=.657
            n.inputs['Scale'].default_value=5.36 if near else 6.18
    opower(cloud,.714 if near else 1.181,('Density',))
    opower(cloud,.775 if near else 1.014,('Emission Strength',))
    m=bpy.data.meshes.new('Ledge / outside edge • '+str(j))
    shell=bmesh.new()
    try:
        bmesh.ops.create_uvsphere(shell,u_segments=22,v_segments=14,radius=1.)
        shell.to_mesh(m)
    finally:shell.free()
    m.update();m.materials.append(cloud)
    def puff(name,radius,markers):
        obj=bpy.data.objects.new('Ledge / '+name,m)
        col.objects.link(obj);obj.display_type='WIRE'
        for f,x,y,z,d in markers:
            obj.location=(x,y,z);obj.scale=V(radius)*max(.0004,d)
            spin=(f-markers[0][0])*.013
            obj.rotation_euler=(.391*spin,-.485*spin,.726*spin)
            for path in ('location','scale','rotation_euler'):obj.keyframe_insert(path,frame=f)
        for fc in obj.animation_data.action.fcurves:
            for v in fc.keyframe_points:v.interpolation='LINEAR'
        out['clouds'].append(name)
    if near:
        puff('Sill / first course',(.951,.579,.948),[
            (2064,6.74,-.21,.42,.04),(2067,6.71,-.516,.249,1.391),
            (2074,6.59,-.691,-.12,1.71),(2082,6.498,-.69,-.84,1.32),
            (2092,6.36,-.83,-3.51,.331),(2099,6.21,-.97,-5.,0.)])
        puff('Popping joint',(.853,.716,1.045),[
            (2064,6.514,-.31,.865,.03),(2067,6.479,-.887,.779,1.068),
            (2074,6.399,-1.37,.338,1.488),(2082,6.137,-1.647,-1.969,1.046),
            (2092,6.012,-1.79,-5.11,.02)])
        puff('Punctured upper return',(1.61,.926,1.33),[
            (2088,6.08,-.38,1.871,.018),(2097,5.841,-.781,1.58,.78),
            (2102,5.811,-1.056,1.386,1.159),(2116,5.7,-1.376,-2.813,1.104),
            (2124,5.471,-1.421,-5.861,.15)])
        puff('Swinging lintel',(.98,.861,1.027),[
            (2110,3.463,-.08,3.251,.107),(2116,3.281,-1.124,2.884,1.08),
            (2123,3.04,-2.154,2.076,1.48)])
        puff('Scudding gust',(2.723,1.934,1.881),[
            (2075,5.16,-.76,3.62,.02),(2078,4.941,-1.43,2.67,.72),
            (2080,4.72,-1.937,2.114,1.178),(2083,4.47,-2.561,1.261,1.239),
            (2087,4.049,-3.53,-.62,1.073),(2091,3.718,-4.409,-2.64,.692),
            (2097,3.431,-5.617,-5.13,0.)])
        puff('Raised lintel',(1.57,.804,1.558),[
            (2089,5.68,-.231,1.38,.011),(2096,5.648,-.35,1.191,.923),
            (2101,5.561,-.411,.793,1.078),(2108,5.461,-.491,-.151,1.27),
            (2115,5.327,-.603,-2.44,1.433),(2123,5.12,-.719,-5.028,1.383)])
        puff('Knee under the fracture',(1.96,1.386,2.58),[
            (2107,5.86,-.18,1.936,.023),(2111,5.69,-.373,1.677,.546),
            (2115,5.539,-.731,1.381,1.029),(2119,5.241,-.823,1.02,1.274),
            (2123,4.913,-1.241,.149,1.488)])
        puff('Outer skin',(1.331,.941,2.08),[
            (2110,7.168,-.511,1.233,.01),(2114,6.951,-.902,1.18,.661),
            (2118,6.715,-.97,.942,1.004),(2123,6.441,-1.271,.597,1.538)])
    else:
        for o in list(col.objects):
            nm=o.name.lower()
            if 'billow 44' in nm or 'plume ' in nm or 'ash 44' in nm or 'cold crushed stone' in nm or 'powdered brick' in nm:
                o.delta_location.y+=.591
                o.delta_scale.y*=.903
        for i,(x,y,z,f) in enumerate([(3.,-.957,6.58,2109),(12.7,-.514,4.51,2116),
                 (16.3,.116,-1.73,2122),(6.3,.173,9.83,2134)]):
            puff('Pulverised stone • '+str(i+1),(4.717,3.319,5.117),[
               (f,x,y,z,.018),(f+8,x+.32,y-.37,z-.16,.77),
               (f+22,x+1.18,y-3.647,z-1.02,1.357),
               (f+43,x+2.13,y-5.618,z-2.79,1.58),
               (f+78,x+3.03,y-6.325,z-6.91,1.719)])

def stonefall(sc,col,out):
    """The panel bursts through its own dust. Fragments inherit the lead
    edge launch velocity and become independent under gravity a beat later."""
    from lightbook import Build,material
    from mathutils import Euler
    rng=Random(9307);u=rng.uniform
    rough=material('Edge / basalt',(.063,.071,.074),.938,.042,.023,4.4)
    slab=material('Edge / mortar',(.139,.146,.158),.856,.027,.047,6.1)
    glass=material('Edge / silver',(.276,.354,.382),.286,.546,.099)
    count=0
    for j,(f,x,y,z) in enumerate([(2065,6.517,-.39,.77),(2075,5.64,-.48,2.461),
                      (2093,6.024,-.376,1.721),(2109,5.016,-.42,2.179),
                      (2112,3.31,-.73,2.8),(2115,4.373,-1.09,2.26)]):
        for i in range(6):
            b=Build(sc,col,43,'Spitting stone %d · %d'%(j,i))
            for k in range(23):
                q=u(.008,.044) if k>2 else u(.034,.107)
                at=V((u(-.42,.51),u(-.16,.16),u(-.51,.51)))
                rot=Euler((u(-3.,3.),u(-2.,2.),u(-2.,2.))).to_matrix()
                b.shard(at,q,.534*q,.851*q,glass if k%9==1 else rough if k%4 else slab,rot)
                count+=1
            o=b.done()
            start=V((x+u(-.414,.322),y+u(-.151,.08),z+u(-.56,.36)))
            vel=V((u(-1.47,.85),u(-3.76,-1.43),u(-.83,.723)))
            spin=V((u(-1.37,1.7),u(-2.,2.),u(-2.2,.73)))
            for a in (-2,0,3,6,11,17,23,30):
                dt=max(0.,a/24.)
                o.location=start+dt*vel-Z*(4.904*dt*dt)
                o.rotation_euler=tuple(dt*spin)
                o.scale=(.0001 if a<0 else .87+min(1.8,dt)*.54,)*3
                for prop in ('location','rotation_euler','scale'):o.keyframe_insert(prop,frame=f+a)
    out['grit']=count

def loose_course(sc,col,bank,out):
    """One lintel, three torn courses and their mortar. Solve a single
    ballistic launch per fragment; no parenting to either camera or stunt."""
    from lightbook import Build,material
    from mathutils import Euler
    rng=Random(44013);u=rng.uniform
    lit=material('Loose / granite',(.143,.129,.117),.661,.036,.017,4.26)
    dust=material('Loose / cement',(.192,.186,.17),.839,.014,.025,7.8)
    steel=material('Loose / bronze',(.071,.072,.069),.359,.674,.038)
    soot=material('Loose / stained mortar',(.049,.058,.066),.89,.025,.018,7.1)
    sc.frame_set(2124);bpy.context.view_layer.update()
    ob=sc.camera
    def floor(f,x,y,d):
        c=M.Camera(ob,bank(ob),bank(ob.data),f)
        return c.p+c.q@V((0.,0.,-d))+c.back(2*x-480.+960.*c.sx,2*y-200.5-960.*c.sy,d)
    launches=[(2124,301,57,2161,239,127,92.36,1.),
        (2126,309,49,2161,238,107,90.17,.832),
        (2133,330,71,2161,281,137,87.19,1.44),
        (2124,318,86,2154,284,159,89.27,1.84)]
    gravity=V((0.,0.,-9.80665));fps=sc.render.fps/sc.render.fps_base
    count=0
    for i,(f,x,y,g,a,b,d,k) in enumerate(launches):
        start=floor(f,x,y,d)
        end=floor(g,a,b,d-2.37)
        T=(g-f)/fps
        velocity=(end-start)/T-gravity*(T*.5)
        # Air entrained by the rim lags behind. The anchors do not inherit
        # the rotation of the solids and dissipate behind the tumbling mass.
        src=next((ob for ob in col.objects if 'Pulverised stone • 1' in ob.name),None)
        if src:
            for idx in range(2):
                smoke=bpy.data.objects.new('Ledge / course halo %02d.%d'%(i,idx),src.data)
                col.objects.link(smoke);smoke.display_type='WIRE'
                for frame in range(f-2,2195,4):
                    dt=max(0.,(frame-f)/fps)
                    time=(2.631 if idx else 3.711)*(1.-math.exp(-dt*(.439 if idx else .303)))
                    size=(.0001 if frame<f else .35+min(1.0,dt)*.971)*(.69 if idx else 1.)
                    smoke.location=start+velocity*time+.5*time**2*gravity+Z*(.791+idx*.961)
                    smoke.scale=V((1.968,1.637,2.267))*size
                    smoke.rotation_euler=(.64*time,.417*i-.32*time,.38*time)
                    for key in ('location','scale','rotation_euler'):smoke.keyframe_insert(key,frame=frame)
        for j in range(9):
            piece=Build(sc,col,44,'Gravity / course %02d • %02d'%(i,j))
            if j:
                sz=u(.027,.21)*k
                rot=Euler((u(0,6.),u(-1.,.83),u(.12,3.9))).to_matrix()
                piece.shard((0.,0.,0.),sz,.428*sz,.618*sz,soot if j%3 else dust,rot)
            else:
                piece.box((0.,0.,0.),(.946*k,.749*k,1.442*k),soot)
                piece.box((0.,-.391*k,0.),(.91*k,.08,1.41*k),lit)
                for n in range(12):
                    sz=u(.046,.214)*k
                    rot=Euler((u(-.47,.5),u(-.6,.5),u(-.8,.4))).to_matrix()
                    piece.shard((u(-.35,.35)*k,u(-.27,.27)*k,.626*k),sz,.87*sz,.684*sz,dust,rot)
                for n in range(3):
                    p=V((k*(-.27+.27*n),-.27*k,.651*k))
                    piece.rod(p,p+V((u(-.081,.089),.062,u(.16,.49))),.034,steel)
            obj=piece.done(.012 if not j else 0.)
            offset=V((u(-1.61,1.73),u(-1.97,.43),u(-1.81,1.93))) if j else V((0.,0.,0.))
            spin=V((u(-1.,1.),u(-1.,1.),u(-1.,1.)))*(.77 if not j else 4.81)
            for fr in sorted(set([f-1,f,*range(f+3,2188,3),2187])):
                dt=(fr-f)/fps
                obj.location=start+dt*(velocity+offset)+(.5*dt**2)*gravity
                obj.scale=(.0001,)*3 if fr<f else (1.,)*3
                obj.rotation_euler=Euler(V((.121,.18+i*.517,.372))+spin*dt)
                for key in ('location','scale','rotation_euler'):obj.keyframe_insert(key,frame=fr)
            count+=1
    out['loose_course']=count

def district(col,out):
    """Re-lay the same street grid on a much longer descent to the river.
    Mixed brick walkups, commercial lofts, rooftop equipment, setback towers
    and a broad avenue converge in the actual horizontal plane of the city."""
    prev=[o for o in col.objects if o.type=='MESH' and 'downtown •' in o.name.lower()]
    base=next((o for o in prev if len(o.data.materials)>=14),None)
    if not base:return
    from lightbook import retire,material
    old=list(base.data.materials)
    for o in prev:retire(o)
    for o in col.objects:
        if 'criss-cross • traffic' in o.name.lower():retire(o)
    rng=Random(436517);u=rng.uniform
    # Eight masonry and glass trades. Haze changes by physical distance;
    # the close roofs are dark with occasional bright roof membrane.
    mats=[]
    palettes=[(1.13,1.,.836),(.62,.817,.957),(.636,.601,.578),(1.103,1.067,1.019),
              (.805,.587,.496),(.93,.676,.539),(.419,.559,.653),(.732,.966,1.142)]
    for i,m in enumerate(old[:8]):
        m=m.copy();m.name='Ledge / Broadway • '+str(i);mats.append(m)
        g=m.node_tree
        for n in list(g.nodes):
            if n.type=='MIX_SHADER' and n.inputs[0].is_linked:
                fade=n.inputs[0].links[0].from_node
                if fade.type=='MAP_RANGE':
                    for k,z in enumerate((2041.,10531.,.013,.73),1):fade.inputs[k].default_value=z
            if n.type=='EMISSION':
                n.inputs['Color'].default_value=(.227,.352,.469,1.)
                n.inputs['Strength'].default_value=.891-.017*i
            if n.type=='MIX_RGB' and 'Lit office' in n.name:
                n.inputs[2].default_value=(.724,.683,.513,1.)
            if n.type=='MIX_RGB' and 'Fenestration' in n.name and not n.inputs[1].is_linked:
                col0=n.inputs[1].default_value
                n.inputs[1].default_value=tuple(col0[k]*palettes[i][k] for k in range(3))+(1.,)
    mats+=old[8:15]
    mats += [material('Broadway • asphalt',(.045,.058,.069),.89,.01,.137),
        material('Broadway • pale edge',(.454,.469,.421),.54,.113,.254),
        material('Broadway • green glass',(.154,.264,.331),.36,.331,.313),
        material('Broadway • metal struts',(.437,.494,.507),.41,.437,.718),
        material('Broadway • shadow glass',(.082,.152,.221),.39,.271,.237)]
    assert len(mats)==20
    pts=[];faces=[];codes=[];buildings=0
    six=((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
    def box(x,y,z,w,d,h,k):
        i=len(pts)
        pts.extend([(x+sx*w*.5,y+sy*d*.5,z+sz*h*.5) for sz in (-1,1)
                    for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))])
        faces.extend(tuple(v+i for v in fc) for fc in six)
        codes.extend((k,)*6)
    low=-148.
    box(-125.,2728.,low-.87,3748.,5540.,1.68,15)
    box(1.,1325.,low+.14,15.34,2655.,.27,16)
    for x in (-6.,.4,6.3):
        box(x,1325.,low+.314,.388,2641.,.13,15)
    for _ in range(290):
        y=u(515.,2600.);x=rng.choice((-1.,1.))*u(2.,9.)
        box(x,y,low+1.14,1.78,4.29,1.714,rng.choice([12,13,14,16]))
    # Compressed distant districts, but no flat skyline or backdrop cards.

    # River-side powerhouse. The dark lower block, enamel bands and three
    # stacks are ordinary solids within the same street grid as the shops.
    mats.extend([material('Avenue / east masonry',(.327,.166,.111),.817,.026,.227),
                 material('Avenue / aged zinc',(.412,.463,.459),.521,.346,.428),
                 material('Avenue / red enamel',(.512,.055,.038),.436,.317,.173),
                 material('Avenue / asphalt roof',(.107,.131,.142),.838,.143,.132)])
    fx,fy=-208.,1487.
    box(fx,fy,low+32.,107.,47.,64.,20)
    box(fx,fy,low+54.,99.,48.,14.,21)
    box(fx,fy,low+64.,109.,49.,1.2,23)
    for x in (-39.,-24.,-9.,6.,21.,36.):
        box(fx+x,fy-24.,low+49.,8.4,1.24,26.,17)
        box(fx+x,fy-24.8,low+60.,9.1,.87,1.7,21)
    for i,x in enumerate((-32.,-15.,17.,36.)):
        h=33.5 if i%3 else 29.
        box(fx+x,fy+5.,low+65.4,8.,7.,3.87,21)
        for j in range(7):
            w=2.86-j*.107
            box(fx+x,fy+5.,low+67.2+h*(j+.5)/7.,w,w,h/7.+.023,21 if j%2 else 22)
    for i in range(8):
        x=fx+u(-44.,46.);y=fy+u(-15.,-4.4)
        box(x,y,low+66.74,6.8,5.1,5.44,21)
        box(x,y,low+69.42,7.03,5.33,.748,23)

    mats.extend([material('Avenue / firebrick',(.174,.118,.092),.866,.086,.168),
        material('Avenue / white roof',(.634,.632,.565),.766,.152,.393),
        material('Avenue / tar felt',(.096,.119,.142),.887,.069,.09),
        material('Avenue / fair weather',(.203,.267,.331),.959,.104,.589),
        material('Avenue / late sun',(.414,.387,.314),.769,.071,.646),
        material('Avenue / pylons',(.174,.194,.198),.683,.083,.182),
        material('Avenue / hazy silver',(.374,.487,.536),.853,.053,.742),
        material('Avenue / cool buildings',(.152,.204,.253),.762,.155,.441)])
    y=524.
    while y<10760.:
        far=y>3170.;middle=y>2020.
        ground=low+138.*ease(y,4730.,10310.)
        depth=u(29.,46.) if not far else u(44.,67.)
        if far:
            box(-.093*y,y,(ground+low)*.5-1.1,.43*y,depth+23.,ground-low+2.2,27 if y<7160. else 30)
        x=-.282*y
        while x<y*.091:
            w=u(13.,30.) if not far else u(19.,39.)
            x+=w+u(1.3,4.8)
            if abs(x)<9.+w*.5 and y<2320.:continue
            if (15.<x<61. and 808.<y<1387.) or (-44.<x<-12. and 768.<y<881.):continue
            d=depth*u(.717,.983)
            h=u(14.,51.) if not far else u(8.,32.)
            if far:
                h*=1.-.566*ease(y,5410.,9910.)
                if 3400.<y<6650. and rng.random()<.024:h+=u(19.,55.)
            if not far and rng.random()<(.087 if not middle else .053):h+=u(14.,56.)
            h*=.766+.21*cos(x*.009+y*.014)+.076*sin(y*.03)
            if y<974.:h+=u(14.,37.)
            if x<-.093*y and y<1378.:h=min(h,51.+.008*y)
            if x>.041*y and y<1060.:h=min(h,64.)
            kind=rng.choice((0,1,1,2,2,2,3,4,5,6,7))
            if far:
                kind=rng.choice((27,31,0,3,1,4,5,6)) if y<7830. else rng.choice((30,27,27,27,1,3,0))
            box(x,y,ground+h*.5,w,d,h,kind);buildings+=1
            if far:
                box(x,y,ground+h,w+.101,d+.214,.634,
                    rng.choice((27,30,27,27,30)) if y>6230. else rng.choice((27,27,29,24,31,31,28)))
                if rng.random()<.46:
                    box(x+w*.124,y-d*.115,ground+h+1.59,.42*w,.318*d,3.74,kind)
                continue
            roof=ground+h
            box(x,y,roof,w+.327,d+.372,.691,rng.choice((9,10,24,25,26,26,29,29,27,27,26)))
            if rng.random()<.65:
                box(x+.21*w,y+.1*d,roof+1.381,.32*w,.25*d,2.89,kind)
            if middle:continue
            for _ in range(rng.randint(1,3)):
                box(x+u(-.31,.36)*w,y+u(-.34,.07)*d,roof+.791,3.21,2.412,1.611,rng.choice((8,9,10,11)))
            if rng.random()<.44:
                box(x,y,roof+2.5,.293,.282,8.41,13)
            if rng.random()<.2:
                for f in range(1,int(h/9.)):
                    box(x,y-d*.5,ground+f*9.,w+.208,.27,.449,8)
        y+=depth+u(3.6,12.6)
    # Bright steel mullions on two real curtain walls; one larger cornice
    # and a narrow glazed pencil tower farther down the avenue.
    for x,y,w,d,h,k in [(24.,1021.,22.,28.,104.,17),(54.,1348.,16.,21.,127.,17),
                         (-27.,837.,24.,28.,77.,19),(-35.,1271.,16.,24.,107.,7),
                         (-118.,974.,23.,34.,86.,6),(-91.,1289.,21.,35.,97.,3)]:
        box(x,y,low+h*.5,w,d,h,k)
        for i in range(1,int(h/3.24)+1):
            box(x,y-d*.5,low+i*3.24,w+.367,.51,1.371,16 if k in (17,18) else 8)
        for i in range(8):
            box(x+w*(i/7.-.5),y-d*.5,low+.5*h,.423,.62,h+.22,21 if k==17 else 18)
        box(x,y,low+h+.719,w+.713,d+.121,1.466,16)
        box(x,y,low+h+2.68,.63*w,.52*d,3.914,k)
        if h>125:
            box(x,y,low+h+5.731,.316*w,.316*d,2.09,16)
            box(x,y,low+h+9.171,.349,.328,12.99,18)
            for side in (-1,1):
                box(x+side*.421*w,y-.477*d,low+96.,1.,1.67,66.,25)
                box(x+side*.316*w,y-.477*d,low+106.,.544,1.148,46.,21)
                box(x+side*.219*w,y,low+h+3.2,.107*w,.532*d,6.471,25)
        if k==17 and h<125.:
            for i in range(6):
                box(x,y-.511*d,low+91.2+i*2.36,w+.215,.726,.813,25)
            box(x,y-.516*d,low+h-.924,w+.318,.714,1.144,21)
    me=bpy.data.meshes.new('Ledge / the avenue • twelve districts')
    me.from_pydata(pts,[],faces)
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',np.asarray(codes,dtype='i'))
    me.update()
    city=bpy.data.objects.new(me.name,me);col.objects.link(city)
    city.matrix_world=base.matrix_world.copy()
    out['district']=[buildings,len(pts),len(faces)]

def catches(sc,col,bank,cast,out):
    """A small spray of fibres spreads into each fixed corner attachment.
    The upper bundle carries the tension. The broken lower anchor falls
    with the shell, then the main line recoils from the loose terminal."""
    mat=next((m for m in bpy.data.materials if 'Threads' in m.name and 'cloud' in m.name),None)
    if not mat:return
    rng=Random(1565)
    for shot,a,b in CUTS[:2]:
        if shot==42:
            sites=[('Chest',(-.352,.218,2.027),(-.21,-.116,3.353),.00157),
                   ('Chest',(-.339,.241,1.982),(2.113,-.115,2.37),.00146)]
        else:
            sites=[('Chest',(-.331,.237,2.065),(6.119,-.122,1.335),.00172),
                   ('Pelvis',(-.278,.229,1.267),(7.005,-.111,.513),.00138),
                   ('Chest',(-.345,.216,1.969),(6.119,-.13,1.366),.00164)]
        for i,(bone,knot,peg,width) in enumerate(sites):
            if (shot==42 and i==0) or (shot==43 and i<2):
                terminal(col[shot],bank,cast,out,sites[i],mat,shot,i,a,b)
            for strand in range(2 if shot==42 else 1):
                name='Ledge / retaining cable %d • %02d'%(shot,i*3+strand+1)
                cr=bpy.data.curves.new(name,'CURVE');cr.dimensions='3D'
                cr.resolution_u=1;cr.bevel_depth=width*(1. if strand==0 else .391)
                cr.bevel_resolution=1;cr.materials.append(mat)
                ob=bpy.data.objects.new(name,cr);col[shot].objects.link(ob)
                poly=cr.splines.new('POLY');poly.points.add(12)
                points=list(poly.points)
                for n,p in enumerate(points):
                    p.co=(*peg,1.);p.radius=(.71+.269*cos(.46*n+.16*i)**2)
                paths=[p.path_from_id('co') for p in points]
                t=M.Tracks(cr,a,b,set())
                dx=rng.uniform(-.1,.071) if strand else 0.
                dz=(-1 if strand==1 else 1)*(.11 if shot==42 else .19)*min(1,strand)
                for f in range(a,b+1):
                    p=cast[1].pose(f)
                    start=socket(p,bone,knot)
                    end=V(peg)+V((dx,0.,dz))
                    snap=ease(f,2108.+i,2114.+i)
                    sag=.011+.031*beat(f,2039,2046,2049,2054)+.31*snap
                    end+=V((.017,-.625,-1.681))*snap
                    for n,(point,path) in enumerate(zip(points,paths)):
                        u=n/(len(points)-1)
                        q=start.lerp(end,u)
                        q.z-=sag*sin(math.pi*u)
                        if strand:q.z+=dz*(u**3-u)
                        q.z+=.004*sin(7.*u+.55*f+2.*i)*sin(math.pi*u)
                        t.push(path,f,(*q,1.),point.co)
                out['wire_keys'][shot]+=t.commit()

def sky(sc):
    """The undercast is smooth on the close lens and layered in the long
    view. Only the two angular world noise fields and their ramps change."""
    if not sc.world or not sc.world.use_nodes:return
    for n in list(sc.world.node_tree.nodes):
        if n.type=='VALTORGB':
            ramp=n.color_ramp.elements
            if len(ramp)==7:
                colours=[(.233,.278,.305),(.382,.459,.487),(.537,.642,.691),
                    (1.034,1.115,1.137),(1.67,1.632,1.468),(2.109,2.022,1.836),(2.641,2.431,2.229)]
                for e,a in zip(ramp,colours):e.color=(*a,1.)
            if len(ramp)==9:
                for e in ramp:
                    r,g,b,_=e.color;e.color=(r*1.036+.018,g*1.044+.026,b*1.016+.023,1.)
        if n.type=='VECT_MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked:
            pin=n.inputs[1]
            if pin.default_value[2]<5.:continue
            for f,v in [(2028,(.752,.817,1.539)),(2066,(.752,.817,1.539)),
                        (2067,(2.419,2.053,5.663)),(2123,(2.419,2.053,5.663)),
                        (2124,(5.671,4.671,14.218)),(2187,(5.671,4.671,14.218))]:
                pin.default_value=v;pin.keyframe_insert('default_value',frame=f)

def sunshine(sc,out):
    group=bpy.data.collections.new('18 / From the cornice');sc.collection.children.link(group)
    rec=bpy.data.collections.new('18 / Broken knuckle rim')
    for o in sc.objects:
        if o.type=='MESH' and o.name.startswith('H '):rec.objects.link(o)
    for o in sc.objects:
        if o.type!='LIGHT':continue
        for n,w in [('hot tendons 42',.877),('cold shoulder 42',.88),('air bounce 42',.814),
                    ('wet shirt 42',.622),('Knuckle plane',1.85),('Silver cloud',1.517),
                    ('Scattered daylight',.728),('hot tendons 43',.868),('cold shoulder 43',.797),
                    ('Side of the exposed floor',.69),('Western opening',.873)]:
            if n in o.name:
                scale(o.data,'energy',w);break
    for n,f in [(42,2058),(43,2100),(44,2161)]:
        sc.frame_set(f);bpy.context.view_layer.update()
        cold=(.782,.897,.982);warm=(.969,.925,.838)
        def shine(name,place,target,width,watts,tint,opening,aspect,linked=False):
            light=card(sc,group,n,name,place,target,width,watts,tint,opening,aspect)
            if linked and len(rec.objects):light.light_linking.receiver_collection=rec
        if n==42:
            shine('Light across the wrist',(-.156,1.37,-3.397),(.587,-.266,-2.98),.277,5.092,
                  warm,51.,2.937,True)
            shine('Pressure • shoulder',(-1.647,.88,-2.61),(-.371,-.116,-3.219),.206,
                  1.836,warm,47.,3.18,True)
            shine('Wet rim above the arm',(-1.151,.973,-3.523),(-.281,-.241,-2.99),.157,
                  2.789,warm,48.,3.291,True)
            shine('Rain on the extensor',(-1.186,.563,-1.981),(-.139,-.241,-2.773),.179,
                  2.241,(.946,.974,.883),49.,4.231,True)
            shine('Jaw return',(.759,.634,-2.78),(-.134,.09,-3.51),.496,1.041,
                  (.984,.948,.827),49.,1.714,True)
            shine('Sky in the fracture',(-1.849,1.084,-1.482),(.765,.39,-3.012),1.139,
                  4.427,cold,89.,1.321)
        if n==43:
            shine('Reflected break',(-1.81,2.662,-8.14),(-1.664,.32,-9.03),1.639,
                 8.742,warm,66.,.526)
            shine('Western pier',(-3.628,2.791,-3.21),(.913,.216,-6.414),2.51,
                 29.98,cold,73.,1.94)
        if n==44:
            shine('Limestone before the shear',(-8.373,8.23,-95.121),(2.052,2.33,-92.43),
                  6.421,633.23,warm,65.,1.54,True)
    out['daylight']=len(group.objects)

def apply(s,ctx):
    if ctx.get('take')!='Collapse' or s.get(STAMP):return {}
    current,sub=s.frame_current,s.frame_subframe
    out={'actors':[],'preserved':[],'marks':{},'wire_keys':{},'lenses':{},'clouds':[]}
    banks={}
    def bank(o):
        if o not in banks:banks[o]=M.Tracks(o,2028,2187,{2028,2067,2124})
        return banks[o]
    try:
        sc=s
        col={j:find_units(sc,j) for j,a,b in CUTS}
        cast=M.find_cast(sc,bank,out)
        if set(cast)!={0,1}:return out
        voice(sc,cast[1].ob,bank,out)
        stone_dust(sc,out)
        pressure(out,sc,cast[1].ob)
        lip(sc,col[42],out)
        panes(sc,col[42],out)
        sleeve(sc,bank,out)
        record(sc,col,bank,cast,out)
        out['keys']=sum(t.commit() for t in banks.values())
        catches(sc,col,bank,cast,out)
        for j in (43,44):breathed(col[j],j,out)
        district(col[44],out)
        stonefall(sc,col[43],out)
        loose_course(sc,col[44],bank,out)
        sky(sc)
        polar(sc)
        shade(sc)
        sunshine(sc,out)
        sc[STAMP]='Three native lens and stunt actions'
        print('EAST FACE',out,flush=True)
        return out
    finally:
        s.frame_set(current,subframe=sub)
        bpy.context.view_layer.update()
