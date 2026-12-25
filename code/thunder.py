"""THUNDER / units 12–14. Panel landing, heel drag and ruptured restraint.
Blender 4.5; bake into the existing Corridor stage after the Riverglass, Steam
and lens passes. All units in metres. No image input, render handlers or drivers.
"""
from math import pi, sin, cos
from collections import Counter
import re
import bpy
import numpy as np
from mathutils import Vector, Matrix
import movement as M
import titan as T
import expression3 as E
import anatomy_hulk as H
from anatomy_hulk import gate, sat, xyz, g, mul
from keyring import appearance, card, curves
from cues import alter

START,MID,END=765,789,839
STAMP='Thunder / release 1'
V=Vector
TAG='14 / Thunder • '
def ramp(f,rows):
    return M.rail(f,rows)

def keys(target,name,rows):
    for frame,val in rows:
        setattr(target,name,val)
        target.keyframe_insert(data_path=name,frame=frame,group='14  /  Thunder')
    for fc in curves(target.id_data,target.path_from_id(name)):
        for pt in fc.keyframe_points:
            if name not in ('hide_render','hide_viewport') and 622.4<=pt.co.x<=840.:pt.interpolation='LINEAR'

def cue(target,name,weight=1.):
    keys(target,name,[(764.45,0.),(764.55,weight),(839.45,weight),(839.55,0.)])

def surface(name,c,r=.38,metal=.0,coat=.0):
    m=bpy.data.materials.new(TAG+name);m.use_nodes=True
    m.diffuse_color=(*c,1.)
    n=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    for label,v in [('Base Color',(*c,1.)),('Roughness',r),('Metallic',metal),
                    ('Coat Weight',coat),('Coat Roughness',.157)]:
        n.inputs[label].default_value=v
    return m,n

def shade(m,colour=None,spec=None,wet=None,attr=None):
    # A direct bypass when the unit isn't shooting. Dampen the diffuse
    # response independently of the layer of perspiration on the clear coat.
    if not m or not m.use_nodes:return
    nt=m.node_tree
    bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    y=min(q.location.y for q in nt.nodes)-410.
    def node(t,x,dy,l):
        n=nt.nodes.new('ShaderNode'+t);n.location=x,y+dy;n.label='Thunder • '+l
        return n
    def feed(pin,dest):
        if pin.is_linked:nt.links.new(pin.links[0].from_socket,dest)
        else:dest.default_value=pin.default_value
    q=node('Value',-1360,0,'cut guard').outputs[0];cue(q,'default_value')
    if colour is not None:
        n=node('MixRGB',-198,200,'diffuse response');n.blend_type='MULTIPLY'
        feed(bs.inputs['Base Color'],n.inputs[1]);nt.links.new(q,n.inputs[0])
        if isinstance(colour,str):
            a=node('Attribute',-517,262,'tissue');a.attribute_name=colour
            nt.links.new(a.outputs['Color'],n.inputs[2])
        else:n.inputs[2].default_value=(*colour,1.)
        nt.links.new(n.outputs[0],bs.inputs['Base Color'])
    if spec:
        for i,(label,fac) in enumerate(spec.items()):
            pin=bs.inputs.get(label)
            if not pin or (not pin.is_linked and curves(nt,pin.path_from_id('default_value'))):continue
            k=node('Math',-950,-208*i-120,label);k.operation='MULTIPLY_ADD'
            nt.links.new(q,k.inputs[0]);k.inputs[1].default_value=fac-1.;k.inputs[2].default_value=1.
            n=node('Math',-699,-208*i-118,'weighted '+label);n.operation='MULTIPLY'
            nt.links.new(k.outputs[0],n.inputs[0]);feed(pin,n.inputs[1]);nt.links.new(n.outputs[0],pin)
    if wet:
        a=node('Attribute',-1246,314,'beads');a.attribute_name=attr
        k=node('Math',-915,280,'saline');k.operation='MULTIPLY'
        nt.links.new(q,k.inputs[0]);nt.links.new(a.outputs['Fac'],k.inputs[1])
        for i,(label,amount) in enumerate(zip(('Roughness','Coat Weight','Coat Roughness','Specular IOR Level'),wet)):
            pin=bs.inputs[label]
            n=node('Math',-245,-137-i*207,label);n.operation='MULTIPLY_ADD';n.use_clamp=True
            nt.links.new(k.outputs[0],n.inputs[0]);n.inputs[1].default_value=amount
            feed(pin,n.inputs[2]);nt.links.new(n.outputs[0],pin)

def light_cut(o,mul):
    # Restricted-range action modifiers leave the authored channels, including
    # all handles and sub-frame motion on the two earlier takes, untouched.
    d=o.data;fc=curves(d,'energy')
    if not fc:
        v=d.energy
        keys(d,'energy',[(764.45,v),(764.55,v*mul),(839.45,v*mul),(839.55,v)])
        return
    for c in fc:
        mod=c.modifiers.new('GENERATOR');mod.use_additive=False
        mod.poly_order=1;mod.coefficients=(0.,0.)
        mod.use_influence=True;mod.influence=1.-mul
        mod.use_restricted_range=True;mod.frame_end=839.49;mod.frame_start=764.51

def corrective(p,title,d,track=None,limit=.044):
    # Make the preceding shutter sample a true hold, including subframes.
    # Both eyes, the jaw and the stubble share the exact same shot gate.
    if not track:track=[(764,0.),(765,1.),(839,1.),(840,0.)]
    lo,hi=track[1][1],track[-2][1]
    track=[(764.45,0.),(764.55,lo)]+track[1:-1]+[(839.45,hi),(839.55,0.)]
    E.correction(p,title,d,track,limit)

def cry(p,P):
    # Inhale and flare the alar wings. Work in the already open (not the
    # neutral) articulation for the lower lip so the chin pad, apron of
    # follicles and the vermilion stay together on the consonant release.
    x,y,z=P.T;u=x-.009
    a=abs(u)
    front=gate(y,-.09,-.196)
    lower=gate(z,2.418,2.376)*gate(z,2.268,2.309)
    lip=g(u,.073)*g(z-2.355,.038)
    pad=g(a-.042,.071)*g(z-2.324,.071)
    jaw=g(a-.102,.043)*g(z-2.389,.065)
    bridge=g(x-.002,.029)*g(z-2.558,.034)
    wings=g(abs(x)-.034,.0237)*g(z-2.538,.0197)
    depth=(.0092*lip+.0068*pad+.0028*jaw)*lower
    rise=(.0058*lip+.0027*pad+.00124*jaw)*lower
    breadth=(.0053*jaw+.00183*pad)*np.tanh(u/.028)
    if p.label in ('teeth','oral','cavity'):
        depth*=.34;rise*=.519;breadth*=.31
    nose=.00474*wings+.00206*bridge
    nudge=xyz(breadth+np.tanh(x/.017)*nose,
              -depth-.00187*wings-.00171*bridge,
              rise+.00072*wings-.00062*bridge)
    corrective(p,'Thunder • chin pad and alar wings',mul(nudge,front),
        [(764,0.),(765,.164),(772,.21),(779,.71),(784,.9),
         (789,1.),(794,.958),(799,.458),(803,.185),(818,.169),(839,.127),(840,.0)],.017)

def portrait(s,report):
    rig=next(o for o in s.objects if o.type=='ARMATURE' and 'Hulk' in o.name)
    head=[];hair=[];body=[];eyes=[];mouth=[];lashes=[]
    sweat='Thunder • saline';dye='Thunder • blanch'
    cache=set()
    for ob in list(H._objects(s)):
        who=T._identity(ob)
        part=who[1] if who and who[0]=='live' else None
        if 'Barycentric follicle' in ob.name:part='whisker'
        if 'Corneoscleral cup' in ob.name:part='globe'
        if 'Orbicularis & punctum' in ob.name:part='cuff'
        if part in ('curl','wisp','scalp','grey','fibres') or ('Titan' in ob.name and any(k in ob.name.lower() for k in ['curl','lock','strand','hair','comb','temple'])):
            hair.append(ob);continue
        if part in ('body','vasculature','carpal','folds','nail','hand') or ob.name.startswith('H  /  Fine hair'):body.append(ob)
        if part in ('head','brow','beard','whisker','fold','lip','cuff'):head.append(ob)
        if part in ('globe','cuff'):eyes.append(ob)
        if part=='whisker':lashes.append(ob)
        if part in ('teeth','lip','cavity','oral'):mouth.append(ob)
        if part not in ('head','beard','fold','lip','cavity','oral','whisker','brow','teeth','body','globe','cuff'):continue
        if ob.data.as_pointer() in cache:continue
        cache.add(ob.data.as_pointer())
        p=E.at(part,ob,'Corridor',MID,report)
        if part=='globe':
            # Roll the eye slightly up under the ridge during the second heave.
            d=np.zeros_like(p.v);d[:,2]=.00123;d[:,0]=-.00073
            corrective(p,'Thunder • glance',d,[(764,0.),(765,.38),(774,.11),(787,.42),(796,.21),(808,.79),(822,.97),(834,.64),(839,.32),(840,0.)])
            continue
        if part=='cuff':
            E.point(p,dye,H.col(p.n,(.778,.785,.718)))
            E.point(p,sweat,np.full(p.n,.148,dtype='f'))
            x,y,z=p.v.T
            a=abs(x)-.0652;h=z-2.5911-a*.034
            f=g(a,.0228)*g(h,.0139)
            d=xyz(-np.sign(x)*.042*a*f,-.00067*f,(.00256*gate(h,-.003,-.007)-.00174*gate(h,.002,.006))*f)
            corrective(p,'Thunder • orbicular squeeze',d,[(764,0.),(765,.08),(773,.23),(785,.97),(789,.957),(793,.844),(803,.37),(808,.11),(819,.42),(839,.31),(840,0.)])
            continue
        if part in ('head','body'):
            x,y,z=p.v.T;a=np.abs(x)
            front=gate(y,-.079,-.219)
            fleck=H._field(x,y,z,.00347 if part=='head' else .00951,12349)
            cloud=H._field(x,y,z,.0179 if part=='head' else .0712,2093)
            moisture=sat(.412+1.54*fleck+.62*cloud)
            if part=='head':
                cheek=g(a-.115,.043)*g(z-2.476,.092)
                bridge=g(a,.036)*g(z-2.547,.027)
                orbital=g(a-.068,.06)*g(z-2.605,.032)
                jaw=g(a-.081,.082)*g(z-2.401,.038)
                furrow=g(a-.083+.52*(z-2.498),.0078)*g(z-2.508,.052)
                nose=g(a-.03,.013)*g(z-2.529,.006)
                light=.774+front*(.165*cheek+.153*bridge+.112*jaw-.306*orbital-.238*furrow-.258*nose)
                mask=sat(front*(.13+.77*cheek+.63*jaw+.76*bridge)+.23)
                tones=(1.02,1.019,.913)
            else:
                chest=gate(z,1.5,1.96)*gate(a,.63,.31)
                hand=gate(a,.78,1.06)
                light=.762+.13*hand+.026*chest+.065*cloud
                mask=sat(.261+.446*gate(z,1.41,2.11)+.275*hand+.251*chest)
                tones=(1.063,1.034,.944)
            E.point(p,dye,mul(H.col(p.n,tones),np.clip(light*(1.+.081*fleck),.254,1.45)))
            E.point(p,sweat,mask*(.125+.875*moisture))
            shade(ob.active_material,dye,None,(-.167,.254,-.119,.108),sweat)
            if part=='body':continue
        # The lips, wet inner cheek, dental arches and beard move together.
        # Compress the distal arch and soften the sharp slash at each corner.
        P=T._sample(p,MID);x,y,z=P.T;u=x-.011
        a=np.abs(u);sign=np.sign(u)
        region=gate(y,-.09,-.203)*gate(z,2.554,2.492)*gate(z,2.271,2.347)
        oral=g(u,.102)*g(z-2.418,.084)
        mid=g(u,.063)*g(z-2.421,.053)
        jowl=g(a-.122,.044)*g(z-2.42,.071)
        commissure=g(a-.089,.0187)*g(z-2.42,.051)
        low=gate(z,2.432,2.361)
        d=xyz(-.146*u*oral-.00493*sign*commissure+.0049*sign*jowl,
              -.0037*jowl-.00172*mid+.00187*commissure,
              .0079*low*oral-.00164*commissure+.00108*jowl)
        if part=='teeth' and p.n==3200:
            q=p.v.reshape(16,200,3);lower=(np.arange(16)%2==0)[:,None]
            z0=q[:,:,2];fr=(z0-z0.min(1)[:,None])/np.maximum(1.e-6,np.ptp(z0,axis=1)[:,None])
            edge=np.where(lower,fr,1.-fr)
            d[:,2]+=np.where(lower,-.00341*edge,.00152*edge).ravel()
            d[:,1]+=.0017*lower.repeat(200,axis=1).ravel()
            dental=np.zeros_like(p.v)
            dental[:,2]=np.where(lower,.00406*edge,-.00031*edge).ravel()
            dental[:,1]=np.where(lower,-.00226*edge,.00021*edge).ravel()
            corrective(p,'Thunder • lower incisor catch',dental,
                [(764,0.),(765,.0),(775,.0),(781,.566),(788,1.),(792,.94),(799,.0),(839,.0),(840,.0)])
            c=np.where(lower,.597,1.117)*(.81+.22*edge)
            E.point(p,dye,mul(H.col(p.n,(.971,1.126,1.37)),c.ravel()))
            shade(ob.active_material,dye,{'Specular IOR Level':.68})
        if part=='lip':
            shade(ob.active_material,(.698,.742,.689),{'Coat Weight':.48,'Specular IOR Level':.73})
        corrective(p,'Thunder • masseter and bite',mul(d,region),limit=.021)
        bite(p)
        cry(p,P)
        if part=='head':
            face=gate(y,-.10,-.211)
            mask=face*sat(g(a-.128,.038)*g(z-2.471,.093)+g(a-.067,.068)*g(z-2.635,.029)*gate(z,2.601,2.619))
            sm,lg=T._smooth_live(p,P,mask)
            corrective(p,'Thunder • repose',mul(.53*sm+.691*lg,mask),limit=.009)
        if part in ('head','brow','fold','whisker','beard'):
            ridge=g(a-.062,.061)*g(z-2.621,.021)*gate(y,-.132,-.243)
            safety=gate(z,2.597,2.616)
            lower=gate(a,.095,.042)
            corrective(p,'Thunder • brow contraction',mul(xyz(-.00174*sign,-.00431,-.00226-.0027*lower),safety*ridge),limit=.008)
    report['cast']=[len(q) for q in [head,hair,body,eyes,mouth,lashes]]
    return rig,head,hair,body,eyes,mouth,lashes

def blocking(s,col,rig,report):
    cam=s.camera;glass=cam.data
    assert 'Breaking free' in cam.name or '14' in cam.name,cam.name
    # Native camera 14 only. Offset the close focus toward the actual new
    # saline surface; the previous locator followed the retired eyeball.
    eye=bpy.data.objects.new(TAG+'focus  /  waterline',None);col.objects.link(eye)
    eye.empty_display_type='CIRCLE';eye.empty_display_size=.019
    eye.parent=rig;eye.parent_type='BONE';eye.parent_bone='Head'
    bone=rig.data.bones['Head']
    eye.matrix_parent_inverse=Matrix.Identity(4) if bone.use_relative_parent else Matrix.Translation((0.,-bone.length,0.))@bone.matrix_local.inverted_safe()
    eye.location=(.003,-.284,2.578)
    glass.dof.use_dof=True;glass.dof.focus_object=eye;glass.dof.focus_subtarget=''
    keys(glass.dof,'aperture_fstop',[(765,1.93),(773,2.03),(789,2.33),(798,2.12),(807,1.52),(818,1.11),(829,.926),(839,1.015)])
    rail=[(765,.023,-.004,1.031),(770,.009,.001,.992),(778,.014,.009,.988),
          (785,.014,.002,.992),(789,-.004,-.008,.989),(795,-.002,-.004,.994),
          (800,-.021,.006,.989),(804,-.029,.018,.951),(810,-.002,.009,1.027),
          (815,-.006,-.009,1.058),(819,-.016,-.012,1.031),(823,-.007,-.022,1.082),
          (828,-.001,-.006,1.093),(833,-.009,-.004,1.122),(839,.003,.007,1.166)]
    moves={f:ramp(f,rail) for f in range(START,END+1)}
    for i,name in enumerate(('shift_x','shift_y','lens')):
        alter(glass,name,{f:(-v[i] if i==0 else v[i]) for f,v in moves.items()},i==2)
    tracks=M.Tracks(rig,s.frame_start,s.frame_end,{765})
    roll=M.Rig(rig,tracks)
    assert not roll.bad,roll.bad
    marks={}
    for f in range(START,END+1):
        h=roll.pose(f)
        yaw,pitch,tilt=ramp(f,[(765,-29.4,-3.18,-1.21),(771,-3.4,-1.3,-.3),(778,2.68,2.94,-.73),
              (789,3.73,.92,-.72),(796,2.73,-.61,-.67),(804,1.28,1.484,3.98),
              (814,4.18,1.83,.748),(823,3.81,3.14,.75),(830,1.92,6.76,1.29),(839,1.83,8.89,1.14)])
        if f>=765:h.rotate('Head',h.rot('Head')@M.R(yaw,pitch,tilt))
        q=h.rot('Head')
        focus=h.at('Head')+q@((V((.0,-.273,2.583))-bone.head_local)*h.world.to_scale().x)
        marks[f]={'eye':focus,'skull':h.skull(),'chest':h.at('Chest')}
        for sd in (-1,1):
            a=M.suf(sd);key='Hand'+a
            t=f+(.27 if sd<0 else -.42)
            # Let elbows go before fingers; pull both palms toward the
            # sternum, then extend them abruptly as the line peels away.
            inset,lift,ahead,weight=ramp(t,[(810,0.,0.,0.,0.),(814,.053,.088,.007,.46),
                (818,.154,.126,.034,.923),(821,.20,.076,.043,.96),
                (825,.211,-.022,.039,.98),(828,.212,-.074,.006,.99),
                (832,.186,-.146,.003,.974),(836,.151,-.123,.017,.981),
                (839,.202,-.227,.071,.989)])
            wrist=h.at(key);elbow=h.at('Forearm'+a);shoulder=h.at('UpperArm'+a)
            if weight>.0001:
                goal=wrist+V((-sd*inset+M.ease(f,821,830)*(.027 if sd<0 else .051),-ahead,lift+(.049 if sd<0 else -.044)))
                pole=elbow+V((sd*.105,.23,.056))
                h.ik(sd,False,goal,pole,weight,keep_tip=True)
                flare=M.ease(t,819.,836.)
                open_=M.ease(t,822.5,834.7)
                dst=V((sd*(.141+.728*flare),-.48-.259*flare,-.84+1.09*flare))
                dorsal=V((sd*(.64-.53*flare),.574+.34*flare,.14+.11*flare))
                h.wrist(sd,dst,dorsal,weight*.913)
                h.fingers(sd,(.717-.648*open_,.819-.721*open_,.891-.768*open_,.936-.73*open_,.673-.501*open_),3.7+9.41*open_,weight*.891)
            marks[f][a]=(h.at(key),h.at('Forearm'+a),shoulder,wrist,elbow)
        if h.dirty:h.write()
    report['performance']=tracks.commit()
    # Retime the old wrist and elbow drag curves with the same exact offsets.
    # Their wall terminals, and every frame of the preceding heel insert, stay put.
    adjusted=0
    for o in list(bpy.data.objects):
        if o.type!='CURVE' or not o.name.startswith('Drag .') or not o.data.splines:continue
        part=o.name.split('•')[-1].strip()
        j=0 if part.startswith('wrist') else 1 if part.startswith('elbow') else -1
        a='.R' if '.R' in part else '.L'
        if j<0:continue
        sp=o.data.splines[0];tr=M.Tracks(o.data,s.frame_start,s.frame_end,{765})
        if not tr.ok or not tr.action or len(sp.points)<2:continue
        for i,pt in enumerate(sp.points):
            path=pt.path_from_id('co')
            for f in range(810,840):
                m=marks[f][a];offset=(m[j]-m[j+3])*(1.-i/(len(sp.points)-1))
                pos=tr.read(path,f,pt.co)
                tr.push(path,f,(*(V(pos[:3])+offset),pos[3]),pt.co)
        adjusted+=tr.commit()
    report['drag_channels']=adjusted
    s.frame_set(MID);bpy.context.view_layer.update()
    return marks

def cabinet(s,col):
    # Physical reverse-facing enclosures, in the recess between two wall
    # units. An overhead cable tray connects these to the original bus bars.
    dark=surface('baked enamel',(.021,.032,.037),.411,.324)[0]
    blue=surface('panel door',(.036,.059,.061),.383,.486)[0]
    steel=surface('cold rolled cross-rail',(.134,.173,.182),.273,.662)[0]
    shadow=surface('undercut',(.0031,.006,.0072),.484,.11)[0]
    yellow=surface('bonding clamp',(.42,.277,.043),.386,.33)[0]
    pts=[];faces=[];mat=[]
    def box(x,y,z,w,d,h,k):
        i=len(pts);pts.extend([(x+a*w*.5,y+b*d*.5,z+c*h*.5) for a,b,c in
           [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
        faces.extend([tuple(i+n for n in q) for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
        mat.extend([k]*6)
    for side in [-1,1]:
        x=1.381*side;y=-21.472
        box(x,y,1.454,1.14,.53,2.913,0)
        box(x,y-.292,1.447,1.059,.062,2.773,1 if side>0 else 0)
        box(x+.50*side,y-.329,1.41,.034,.04,2.739,2)
        box(x-.54*side,y-.316,1.417,.034,.059,2.795,2)
        box(x-.355*side,y-.374,1.579,.046,.114,.257,3)
        box(x-.355*side,y-.405,1.604,.031,.048,.217,2)
        box(x,y-.335,2.415,.94,.027,.371,3)
        for i in range(8):box(x,y-.359,2.28+.043*i,.932,.054,.024,1)
        for i in range(3):box(x,y-.36,.376+.085*i,.856,.019,.023,3)
        # Two short, closed inspection bays along the side runs.
        for j in range(2):
            u=side*1.709;d=-22.39+1.681*j
            box(u,d,1.453,.093,1.651,2.812,0)
            box(u-.05*side,d,1.403,.021,1.534,2.59,1)
            box(u-.073*side,d-.708,1.403,.037,.061,2.571,2)
            box(u-.105*side,d-.519,1.578,.121,.045,.247,3)
    box(0.,-21.107,2.223,1.727,.146,1.819,0)
    box(0.,-21.191,2.395,1.446,.038,.907,3)
    for i in range(27):box((i-13)*.0531,-21.236,2.386,.022,.093,.881,1)
    for i in range(3):box(0.,-21.269,1.958+i*.429,1.523,.098,.038,2)
    for z,d,w in [(2.929,-21.867,4.12),(2.824,-21.993,4.17),(2.971,-22.52,4.15)]:
        box(0.,d,z,w,.103,.054,2);box(0.,d,z+.044,w,.082,.051,0)
    for i in range(11):box((i-5)*.368,-22.17,2.968,.037,.792,.053,1)
    for side in [-1,1]:
        x=.94*side
        box(x,-21.936,2.683,.062,.115,.409,2)
        box(x,-21.959,2.487,.094,.138,.067,0)
        box(x,-21.979,2.451,.097,.139,.015,4)
    me=bpy.data.meshes.new(TAG+'switchboard / interlock')
    me.from_pydata(pts,[],faces);me.update()
    for m in (dark,blue,steel,shadow,yellow):me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(mat,'i'))
    o=bpy.data.objects.new(me.name,me);col.objects.link(o)
    bevel=o.modifiers.new('Turned seams','BEVEL');bevel.width=.0047;bevel.segments=2;bevel.harden_normals=True
    appearance(o,765,839)
    tube=bpy.data.curves.new(TAG+'earthing loop','CURVE');tube.dimensions='3D';tube.bevel_depth=.0082;tube.bevel_resolution=2
    tube.materials.append(yellow)
    for i,x in enumerate([.41,.487,-.732]):
        sp=tube.splines.new('POLY');sp.points.add(23)
        for j,v in enumerate(sp.points):
            a=j*pi/23
            v.co=(x-.057*cos(a),-22.171-.185*sin(a)+.031*i,3.026-(.242-.053*i)*sin(a),1.)
    o=bpy.data.objects.new(tube.name,tube);col.objects.link(o);appearance(o,765,839)

def draw_silk(s,col,marks,report):
    # The original primary plies follow the DQ skinned shoulder via their
    # wound knots. Sample them as the actual attachment points for the tear.
    loom={}
    for ob in list(s.objects):
        m=re.search(r'Brace (\d+)\s+•\s+ply (\d+)',ob.name)
        if not m or ob.type!='CURVE' or not ob.data.splines:continue
        arm,ply=map(int,m.groups())
        if ply==1:loom[arm]=(ob.data.splines[0].points,M.Tracks(ob.data,765,839,set()))
        factor={1:.536,2:.317,3:.39,4:.192,5:1.027,6:.774,7:.366,8:.743,9:.201,10:.472,11:.584,12:.547,13:.761,14:.976,15:.88}.get(arm,.797)
        # Each Brace has its own render/viewport gate, authored in the
        # original silk solve: test this explicitly before editing its data.
        fs=curves(ob,'hide_render')
        if fs and fs[0].evaluate(764)>.5 and not curves(ob.data,'bevel_depth'):
            width=ob.data.bevel_depth
            keys(ob.data,'bevel_depth',[(764,width),(765,width*factor),(807,width*factor),
                   (818,width*factor*.62),(828,width*factor*.76),(839,width*factor*.613),(840,width)])
    report['knots']=len(loom)
    if not {1,5,6,14,16}.issubset(loom):return
    def anchor(f,k,u):
        pts,tr=loom[k];v=pts[round((len(pts)-1)*u)]
        return V(tr.read(v.path_from_id('co'),f,v.co)[:3])
    def skeleton(f):
        def p(k,u):return anchor(f,k,u)
        m=marks[f];r,re,rs=m['.R'][:3];l,le,ls=m['.L'][:3]
        a=p(5,0);b=p(5,.5);c=p(5,1);d=p(6,1);e=p(6,.5);k=p(14,0)
        # Fan the adhesive outward over the rounded front of the deltoid.
        a+=V((-.018,-.019,.027));b+=V((.022,-.032,.035))
        d+=V((-.025,-.037,.03));e+=V((-.009,-.026,.033))
        ridge=p(1,.5);w=p(14,.5);v=p(14,1);t=p(16,1)
        # The neck-side adhesive climbs onto the trapezius. The rear span is
        # anchored in the channel behind, not stretched to an arbitrary ray.
        j=a.lerp(m['skull'],.81)+V((-.021,.076,.091))
        top=ridge.lerp(a,.761)+V((-.01,-.003,.054))
        ledge=V((-1.672,-22.611,2.281))
        wall=V((1.658,-23.856,1.65))
        return {'wall':wall,'rack':ledge,'a':a,'b':b,'c':c,'d':d,'e':e,'k':k,'v':v,
                'w':w,'t':t,'ridge':ridge,'top':top,'j':j,
                'rs':rs+V((-.051,-.042,.137)),'ls':ls+V((.052,-.027,.154)),
                'r':r.lerp(re,.17)+V((.029,-.074,.021)),
                'l':l.lerp(le,.12)+V((-.021,-.079,.031)),
                're':re+V((.019,-.091,.016)),'le':le+V((-.026,-.09,.033)),
                'under':m['chest']+V((-.159,-.383,-.694)),
                'post':V((-.881,-21.839,.621)),'drop':V((.907,-21.879,.604)),
                'rfoot':V((-.759,-23.064,.314)),'lfoot':V((.712,-23.113,.417)),
                'rflank':m['chest']+V((-.37,-.32,-.399)),
                'lflank':m['chest']+V((.389,-.289,-.42))}
    # (anchors, number of finer filaments, core radius mm, spread mm,
    #  diffuse albedo, first frame in tension, time at which it parts)
    family=[('rack top j',16,3.21,37,.389,765,816),('ridge top j',5,1.48,21,.304,765,821),
            ('j top a b',7,1.98,5.9,.379,765,832),('rack d e',3,.87,15,.143,765,823),
            ('d e b c',5,1.09,12,.149,765,831),('d b',2,.777,17,.092,765,819),
            ('a e',2,.79,16,.109,765,817),('b c k w',3,1.347,27,.133,765,835),
            ('k w le',3,1.37,27,.13,766,839),('ls le w',3,1.36,37,.171,769,838),
            ('r e c',4,1.51,43,.192,808,839),('re b t',5,1.49,41,.213,809,839),
            ('r post',9,2.23,69,.343,810,839),('r t',8,2.57,48,.294,815,839),
            ('l drop',9,2.07,69,.291,810,839),('l t',8,2.33,46,.258,810,839),
            ('under wall',9,3.86,54,.027,812,842),('t wall',4,1.273,57,.047,813,845),
            ('r rfoot',8,2.28,67,.211,816,844),('l lfoot',7,2.32,59,.247,816,844),
            ('r rflank',8,1.99,52,.254,821,845),('l lflank',9,1.94,49,.249,821,845),
            ('rflank under lflank',4,1.78,53,.19,824,846)]
    rng=np.random.default_rng(71214);paths=[];rows=43;sides=5
    for line,(which,num,rad,span,tone,begin,end) in enumerate(family):
        for j in range(num):
            phase=rng.uniform(-pi,pi)
            amt=rng.uniform(.19,.91) if j else .135
            paths.append((which.split(),phase,span*.001*amt,begin+rng.uniform(-1.1,2.),end+rng.uniform(-3.,2.71),line,
                       rad*.001*(1. if not j else rng.uniform(.231,.715)),tone*rng.uniform(.711,1.35)))
    N=len(paths);t=np.linspace(0.,1.,rows)[None,:,None]
    geom=np.zeros((N,rows,3));p=np.zeros_like(geom)
    phase=np.array([u[1] for u in paths])[:,None,None]
    spread=np.array([u[2] for u in paths])[:,None,None]
    start=np.array([u[3] for u in paths])[:,None,None]
    end=np.array([u[4] for u in paths])[:,None,None]
    radii=np.array([u[6] for u in paths])[:,None,None]
    pigment=np.array([u[7] for u in paths])[:,None,None]
    theta=np.arange(sides)[None,None,:,None]*(2.*pi/sides)
    unit=lambda v:v/np.maximum(1.e-9,np.linalg.norm(v,axis=-1,keepdims=True))
    phasefield=phase+18.13*t+.374*np.cos(31.61*t+phase)
    pin=np.empty_like(phasefield)
    rnd=rng.uniform(-1.,1.,(N,rows,1))
    nodule=(np.maximum(.0,rnd-.483)/.517)**2.78
    radius=radii*(.732+.569*np.abs(np.sin(phase+55.61*t))**5+.218*rnd+1.803*nodule)
    def sample(f):
        anchors=skeleton(f)
        for i,(chain,_,_,_,_,_,_,_) in enumerate(paths):
            verts=np.array([anchors[name] for name in chain])
            a=np.linspace(0.,len(chain)-1,rows);u=np.minimum(a.astype('i'),len(chain)-2)
            w=(a-u)[:,None]
            geom[i]=verts[u]+w*(verts[u+1]-verts[u])
            pin[i]=np.sin(pi*w)
        lift=gate(f,811.,836.)
        dwell=gate(f,end-11.,end+1.)
        h=phasefield+.021*f+.36*np.cos(.247*f+phase)
        angle=phase+2.87*t+.33*np.sin(7.25*t+phase)
        # Changes in torsion travel along each free half of the spun bundle.
        offset=pin*spread
        p[:]=geom
        p[:,:,0:1]+=.0011*rnd*pin+offset*(.681*np.sin(angle)+.226*np.cos(h))-.021*dwell*pin
        p[:,:,1:2]+=offset*(.622*np.cos(angle)-.42+.229*np.sin(h))-.042*dwell*pin-.027*pin
        p[:,:,2:3]+=offset*(np.sin(angle)+.149*np.sin(h)+.16*rnd)-pin*(.0072+.052*dwell*(1.-lift))
        p[:,:,2:3]+=.047*pin*np.sin(.413*f+9.*t+phase)*dwell
        axis=unit(np.gradient(p,axis=1));e1=unit(np.cross(axis,np.asarray([.035,1.,.012])));e2=unit(np.cross(axis,e1))
        circle=e1[:,:,None,:]*np.cos(theta)+e2[:,:,None,:]*np.sin(theta)
        strength=gate(f,start-5.,start+2.)*gate(f,end+6.,end-1.)
        r=radius*(.03+.97*strength)*(1.+.137*np.cos(phasefield+f*.135))
        return (p[:,:,None,:]+r[:,:,None,:]*circle).astype('f').reshape(-1,3)
    uv=np.arange(N*rows*sides,dtype='i').reshape(N,rows,sides);nxt=np.roll(uv,-1,axis=2)
    faces=np.stack([uv[:,:-1],nxt[:,:-1],nxt[:,1:],uv[:,1:]],axis=3).reshape(-1,4)
    verts=sample(765)
    me=bpy.data.meshes.new(TAG+'split filament bundles');me.from_pydata(verts.tolist(),[],faces.tolist())
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool));me.update()
    mat,bs=surface('silver fibrils',(.217,.293,.327),.234,.184,.362)
    tint='Thunder • birefringence'
    a=me.attributes.new(tint,'FLOAT_COLOR','POINT')
    tone=pigment*(.693+.453*rnd+.863*nodule+.371*np.cos(5.19*phasefield))
    rgb=np.repeat((np.maximum(.008,tone)*np.array([.869,.962,1.0])),sides,axis=1).reshape(-1,3)
    rgba=np.c_[rgb,np.ones(len(rgb))].astype('f');a.data.foreach_set('color',rgba.ravel())
    nt=mat.node_tree;k=nt.nodes.new('ShaderNodeAttribute');k.location=(-394,310);k.attribute_name=tint
    for label in ('Base Color','Emission Color'):nt.links.new(k.outputs['Color'],bs.inputs[label])
    bs.inputs['Emission Strength'].default_value=.423
    me.materials.append(mat)
    o=bpy.data.objects.new(me.name,me);col.objects.link(o);appearance(o,765,839)
    o.shape_key_add(name='Basis',from_mix=False)
    timeline=list(range(765,807,3))+list(range(807,840,2))
    for i,f in enumerate(timeline[1:],1):
        block=o.shape_key_add(name='Tension • '+str(f),from_mix=False)
        block.data.foreach_set('co',sample(f).ravel())
        keys(block,'value',[(timeline[i-1],0.),(f,1.),(timeline[i+1] if i+1<len(timeline) else 840,0.)])
    report['new_plies']=N;report['silk_poses']=len(timeline)
    return [o]+[u for u in s.objects if 'Brace ' in u.name and u.type=='CURVE']

def mist(s,col,report):
    # Re-block the pressure plume between the service bay and the actor.
    # Preserve the advection and bounded falloff of the original three volumes.
    units=0
    cam=s.camera.matrix_world.normalized().copy()
    for o in list(s.objects):
        if o.type!='MESH' or not o.name.startswith('S14 | Rupture •'):continue
        i=int(o.name.split('•')[-1].strip().split('.')[0])
        if i not in (1,2,3):continue
        nt=o.active_material.node_tree
        fog=next((n for n in nt.nodes if n.type=='PRINCIPLED_VOLUME'),None)
        if not fog:fog=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
        power=fog.inputs['Emission Strength'].links[0].from_node.inputs[1]
        density=fog.inputs['Density'].links[0].from_node.inputs[1]
        tone=[(.875,.95,.903,1.),(.536,.733,.784,1.),(.491,.69,.712,1.)][i-1]
        fog.inputs['Emission Color'].default_value=tone
        if i==1:
            schedule=[(765,1.231,1.217),(778,.771,1.07),(789,.83,1.12),(797,1.341,1.36),
                      (804,2.638,1.57),(812,3.116,1.49),(821,3.653,1.61),(829,3.964,1.78),(839,4.138,1.68)]
            marks=[(765,(1.061,-.372,-2.822),(.781,1.418,.864)),(789,(1.074,-.389,-2.919),(.881,1.427,.814)),
                   (804,(1.151,-.347,-2.922),(1.092,1.41,.844)),(817,(1.374,-.337,-2.834),(1.235,1.432,.891)),
                   (829,(1.426,-.103,-2.842),(1.508,1.628,.967)),(839,(1.376,-.277,-2.714),(1.315,1.462,.99))]
        elif i==2:
            schedule=[(765,4.06,1.29),(777,.763,.863),(789,.629,.898),(799,2.179,1.04),(808,4.41,1.237),
                      (817,3.07,1.34),(828,3.21,1.08),(839,2.916,1.062)]
            marks=[(765,(-.792,-.23,-2.692),(.962,1.321,.778)),(789,(-1.093,-.196,-3.014),(1.193,1.309,.778)),
                   (809,(-.971,-.087,-3.169),(1.16,1.386,.826)),(825,(-.774,.129,-3.217),(1.126,1.61,.852)),
                   (839,(-.721,.351,-3.32),(1.066,1.76,.931))]
        else:
            schedule=[(765,.62,.66),(789,.38,.49),(804,.417,.566),(820,.442,.729),(839,.525,.741)]
            marks=[]
        p=power.default_value;d=density.default_value
        keys(power,'default_value',[(f,p*gain) for f,gain,_ in schedule])
        keys(density,'default_value',[(f,d*gain) for f,_,gain in schedule])
        if marks:
            # Reuse the existing action's release key times as well.
            old={int(p.co.x) for fc in curves(o,'location') for p in fc.keyframe_points}
            times=sorted(old.union(f for f,v,w in marks))
            for attr,k in [('location',1),('scale',2)]:
                values=[(m[0],*m[k]) for m in marks]
                keys(o,attr,[(f,cam@V(ramp(f,values)) if k==1 else V(ramp(f,values))) for f in times])
        units+=1
    report['plumes']=units

def illuminate(s,col,cast,marks,silk,report):
    rig,head,hair,body,eyes,mouth,lashes=cast
    for m in list(bpy.data.materials):
        if m.name.startswith(('Switchgear •','Electrical enamel','Housing • Bakelite')):
            shade(m,(.238,.249,.25),{'Specular IOR Level':.43,'Metallic':.73})
        if m.name.startswith('Lamp • fluorescent tube') and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type not in ('EMISSION','BSDF_PRINCIPLED'):continue
                v=n.inputs['Strength' if n.type=='EMISSION' else 'Emission Strength']
                if v.is_linked or curves(m.node_tree,v.path_from_id('default_value')):continue
                u=v.default_value
                keys(v,'default_value',[(764.45,u),(764.55,u*.083),(810,u*.036),(825,u*.018),(839.45,u*.023),(839.55,u)])
    dims={'Light pool.014':.704,'Light pool.015':.441,'Light pool.016':.516,'Light pool.017':.458,
          'Cold shutter • left':.589,'Rage • cheek':.47,'Teeth • small source':.684,'Wet return • eyes':.792,
          'Warm grazing light':.711,'Fire door • graze':.797,'Overhead practical':.637,'Light pool.009':.52,
          'Light pool.003':.361,'Light pool.013':.58,'Smoke • rim':.618,'Binding spark':.664}
    hit=0
    for o in list(s.objects):
        if o.type!='LIGHT':continue
        for name,gain in dims.items():
            if name in o.name:light_cut(o,gain);hit+=1;break
    report['damped_lights']=hit
    cam=s.camera.matrix_world.normalized().copy()
    inv=cam.inverted_safe()
    bank={}
    def receiver(label,obs):
        if label in bank:return bank[label]
        obs=set(obs)
        if not obs:return None
        c=bpy.data.collections.new(TAG+'receivers / '+label)
        for ob in obs:c.objects.link(ob)
        bank[label]=c
        return c
    def lamp(title,target,offset,aim,size,ratio,watts,tone,angle,where,obs):
        group=receiver(where,obs)
        if not group:return
        def at(f):
            mark=marks[f]
            if target in ('.R','.L'):return mark[target][0]
            return mark[target]
        center=at(MID)
        shift=V(offset);look=V(aim)
        ob=card(s,col,14,'Thunder / '+title,inv@(center+shift),inv@(center+look),size,watts[0][1],tone,angle,ratio)
        ob.light_linking.receiver_collection=group
        ob.rotation_euler=(look-shift).to_track_quat('-Z','Y').to_euler()
        frames=list(range(765,840,2))
        keys(ob,'location',[(f,at(f)+shift) for f in frames])
        keys(ob.data,'energy',watts)
    salt=(.858,.965,1.);amber=(1.,.933,.786);grey=(.676,.88,.921)
    lamp('high window / crown','skull',(.341,.293,.536),(.043,-.05,.118),.224,.547,
        [(765,17.43),(777,11.32),(789,14.93),(801,21.21),(817,25.78),(829,27.01),(839,22.37)],salt,62,'groom',hair)
    lamp('rear edge / temples','skull',(-.36,.331,.422),(-.039,-.024,.11),.187,.587,
        [(765,6.86),(779,4.69),(789,5.4),(804,11.26),(819,8.83),(839,6.89)],grey,68,'groom',hair)
    lamp('cold edge / cheek','eye',(-.342,-.409,.292),(-.073,.01,-.075),.261,.542,
        [(765,.194),(776,.078),(789,.061),(804,.088),(817,.041),(827,.066),(839,.097)],grey,54,'portrait',head)
    lamp('rear fringe / jaw','skull',(.286,.278,.344),(.137,-.019,-.064),.238,.928,
        [(765,3.01),(779,.973),(789,.952),(804,1.487),(818,1.163),(827,2.036),(839,3.138)],salt,58,'portrait',head)
    lamp('vent / sideburn','eye',(.47,.105,.069),(.102,.067,-.128),.166,1.66,
        [(765,.931),(776,.522),(789,.432),(804,.436),(816,.358),(839,.664)],amber,58,'portrait',head)
    lamp('under lip / return','eye',(.173,-.396,-.284),(.028,.022,-.224),.114,.337,
        [(765,.018),(775,.029),(784,.068),(789,.096),(794,.078),(800,.022),(812,.018),(839,.012)],grey,34,'portrait',head)
    lamp('salt at the jaw','eye',(.319,-.022,-.223),(.106,.01,-.19),.103,.593,
        [(765,.174),(780,.617),(789,.981),(804,.571),(818,.213),(839,.241)],amber,58,'jaw',lashes)
    lamp('vent reflection','eye',(.074,-.402,.086),(-.028,.0,.005),.056,.281,
        [(765,.058),(778,.083),(789,.098),(804,.099),(819,.078),(839,.048)],salt,41,'eyes',eyes)
    lamp('vault reflection','eye',(.117,-.413,-.189),(.042,-.01,-.114),.19,.392,
        [(765,.017),(778,.045),(789,.072),(796,.055),(804,.178),(819,.072),(839,.043)],(.782,.917,1.),52,'teeth',mouth)
    lamp('upper right / steam source','chest',(.933,-.861,1.324),(.267,-.08,.094),.521,.718,
        [(765,12.71),(779,4.87),(789,4.11),(799,2.95),(811,2.836),(818,3.157),(826,4.91),(839,3.69)],salt,55,'torso',body)
    lamp('scapular ridge','chest',(1.253,.171,.823),(.484,-.083,.113),.097,3.11,
        [(765,4.16),(776,.582),(789,.12),(804,1.134),(817,2.67),(828,3.31),(839,2.28)],salt,54,'torso',body)
    lamp('ribbed shadow','chest',(-.911,.348,.956),(-.313,-.042,.185),.163,1.783,
        [(765,.0),(793,.0),(805,.67),(817,2.378),(828,3.64),(839,3.05)],grey,54,'torso',body)
    lamp('shoulder roll','chest',(.892,.569,1.024),(.369,-.061,.127),.364,1.22,
        [(765,6.18),(774,3.81),(789,4.27),(799,4.29),(811,6.713),(827,7.63),(839,7.65)],amber,60,'torso',body)
    for sd in ('.R','.L'):
        lamp('arm edge '+sd,sd,(-.284 if sd=='.R' else .284,.53,.481),(-.215 if sd=='.R' else .215,.026,.021),.167,2.1,
            [(765,.0),(811,.0),(819,.117),(828,1.043),(835,2.218),(839,2.278)],salt,59,'torso',body)
        lamp('palmar lift '+sd,sd,(-.169 if sd=='.R' else .169,-.691,.554),(-.041 if sd=='.R' else .041,-.117,.0),.368,.784,
            [(765,.0),(811,.0),(819,.638),(828,1.16),(835,1.31),(839,1.54)],amber,65,'palms',[o for o in body if 'hand' in o.name.lower() or 'Carpal' in o.name])
    if silk:
        lamp('silk / fracture','skull',(-.448,.204,.564),(-.442,.008,-.046),.192,1.36,
            [(765,1.38),(781,2.872),(789,3.21),(799,2.38),(810,1.691),(823,.765),(839,.69)],salt,74,'spun',silk)
        lamp('silk / crosslight','chest',(.617,-.192,.894),(.034,-.221,-.37),.214,.613,
            [(765,.497),(795,.714),(811,1.154),(819,3.84),(829,9.33),(839,12.34)],grey,71,'spun',silk)
    service=[o for o in col.objects if o.name.startswith((TAG+'switchboard',TAG+'earthing'))]
    if service:
        group=receiver('service rail',service)
        source=inv@V((.053,-22.856,2.703))
        target=inv@V((-.037,-21.936,2.828))
        fixture=card(s,col,14,'Thunder / bus bar',source,target,.918,.355,salt,91,.16)
        fixture.light_linking.receiver_collection=group
        keys(fixture.data,'energy',[(765,.466),(789,.611),(804,1.062),(816,1.76),
                                  (826,3.711),(834,6.837),(839,7.786)])
    report['banks']={k:len(c.objects) for k,c in bank.items()}

def torso(s,report):
    # Unfold the rib cage on the inhale. The same axial displacement carries
    # both sides of the waistband and its stitching, fading to zero at the knees.
    labels=('Torn corduroy','Waistband','Belt loops','Fly and topstitching','Oxidized waist stud','Frayed tears')
    for o in H._objects(s):
        garment=o.name.startswith('H  /  ') and any(q in o.name for q in labels)
        if not garment and T._identity(o) not in [('live','body'),('live','vasculature')]:continue
        p=E.at('stomach',o,'Corridor',MID,report)
        x,y,z=p.v.T
        if not garment:
            sign=np.sign(x);a=abs(x)
            u=.7547096*(a-.456)-.656059*(z-2.226)
            r=.656059*(a-.456)+.7547096*(z-2.226)
            v=-y-.02
            theta=np.arctan2(r,v)
            cover=gate(a,.347,.481)*gate(u,.398,.212)*gate(np.hypot(v,r),.073,.14)
            finger=.0086*g(r-.121+.325*(u-.12),.019)*gate(v,-.076,.117)
            groove=.0049*g(r-.059+.356*(u-.131),.016)*gate(v,-.02,.103)
            ripple=.00291*np.sin(15.27*theta+u*12.04+.496*sign)+.00171*np.sin(26.61*theta+u*7.86)
            height=cover*(.0069+finger-groove+ripple)
            tension=xyz(.656*sign*height*np.sin(theta),-height*np.cos(theta),.755*height*np.sin(theta))
            corrective(p,'Thunder • deltoid retension',tension,
                [(764,0.),(765,.838),(777,.267),(789,.152),(804,.593),(818,1.),(831,.747),(839,.723),(840,.0)],.014)
        abdomen=gate(z,.51,1.28)*gate(z,2.127,1.536)*gate(abs(x),.621,.429)
        shift=xyz(.167*x*abdomen,.068*y*abdomen,-.215*abdomen)
        corrective(p,'Thunder • costal expansion',shift,
                   [(764,0.),(765,.0),(798,.0),(811,.21),(818,.47),(825,.876),(832,1.),(839,.934),(840,0.)],.255)

def bite(p):
    # Bring the mobile corners over the canines upon closing. The central
    # incisors remain visible under the receding arch between the two cries.
    x,y,z=T._sample(p,805).T
    u=x-.008
    rim=gate(y,-.079,-.193)*gate(z,2.542,2.489)*gate(z,2.333,2.41)
    arch=2.455-.0086*(u/.082)**2
    height=z-arch
    side=g(abs(u)-.064,.031)
    top=g(height,.033)
    lip=gate(.0+abs(u),.132,.085)
    lift=gate(height,.006,-.015)
    close=xyz(-.253*u*top*lip,-.00373*side*top+.0042*lip*lift,
              -.327*height*top*lip*(1.+.377*side)+.00343*lift*lip)
    if p.label=='teeth':close[:,1]+=.00427*side
    corrective(p,'Thunder • canine cover',mul(close,rim),
        [(764,0.),(765,.87),(771,.93),(776,.13),(779,0.),(794,.0),(799,.326),
         (804,.522),(810,.713),(818,.787),(825,.753),(831,.641),(839,.887),(840,0.)],.022)

def veil(s,col,report):
    # Residual vapour from the left manifold and a second, much thinner
    # curl crossing the apron of the set. The two are true bounded gases.
    src=next((o for o in s.objects if o.type=='MESH' and o.name.startswith('S14 | Rupture • 2')),None)
    if not src:return
    cam=s.camera.matrix_world.normalized().copy()
    def lobe(name,marks,tint,k):
        me=src.data.copy();m=src.active_material.copy()
        nt=m.node_tree;nt.animation_data_clear()
        fog=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
        power=fog.inputs['Emission Strength'].links[0].from_node.inputs[1]
        density=fog.inputs['Density'].links[0].from_node.inputs[1]
        fog.inputs['Emission Color'].default_value=(*tint,1.)
        noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
        noise.inputs['Scale'].default_value=k
        wind=noise.inputs[0].links[0].from_node.inputs[1]
        keys(wind,'default_value',[(765,(1.18,.313,.61)),(803,(1.27,.282,.34)),(839,(1.342,.193,-.051))])
        m.name=TAG+name;me.name=TAG+name;me.materials[0]=m
        o=bpy.data.objects.new(TAG+name,me);col.objects.link(o)
        o.rotation_euler=src.rotation_euler.copy()
        o.display_type='WIRE';o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
        keys(o,'location',[(f,cam@V(pos)) for f,pos,scale,p,d in marks])
        keys(o,'scale',[(f,V(scale)) for f,pos,scale,p,d in marks])
        keys(power,'default_value',[(f,p) for f,pos,scale,p,d in marks])
        keys(density,'default_value',[(f,d) for f,pos,scale,p,d in marks])
        appearance(o,765,839)
    lobe('left pressure valve',[
        (765,(-.62,-.14,-2.59),(1.256,1.184,.612),.796,5.18),
        (783,(-.746,.019,-2.658),(1.202,1.05,.631),.537,4.25),
        (792,(-.771,.054,-2.621),(1.274,1.037,.597),.548,4.362),
        (804,(-.914,.177,-2.459),(1.323,1.382,.614),.817,5.13),
        (811,(-.92,.171,-2.506),(1.278,1.552,.598),.931,5.27),
        (818,(-.875,.241,-2.491),(1.105,1.759,.594),.674,5.46),
        (828,(-.697,.297,-2.667),(1.026,1.903,.635),.547,5.34),
        (839,(-.621,.344,-2.752),(.963,2.107,.671),.493,4.237)],
        (.568,.771,.817),6.48)
    lobe('rolling dust over the apron',[
        (765,(-.132,-.164,-.877),(1.434,1.026,.331),.353,3.68),
        (772,(-.175,-.207,-.683),(1.426,1.019,.361),.187,1.453),
        (777,(-.269,-.226,-.813),(1.424,1.047,.386),.046,.697),
        (789,(-.362,-.271,-.919),(1.428,1.154,.428),.028,.419),
        (804,(-.441,-.217,-.862),(1.603,1.238,.469),.052,.729),
        (818,(-.318,-.163,-.889),(1.839,1.369,.517),.129,1.401),
        (827,(-.25,-.094,-.943),(2.015,1.416,.549),.092,1.014),
        (839,(-.161,.029,-1.104),(2.186,1.538,.569),.094,1.138)],
        (.477,.658,.697),4.79)
    report['plumes']+=2

def droplets(s,cast,report):
    # Actual beads of sweat in the grazing light. Barycentric adhesion keeps
    # the base of every bead in the same triangle through cheek compression.
    head=next((o for o in cast[1] if T._identity(o)==('live','head')),None)
    if not head:return
    report.setdefault('anatomy',{})
    p=E.at('head',head,'Corridor',MID,report)
    me=head.data
    me.calc_loop_triangles()
    tri=np.empty((len(me.loop_triangles),3),dtype='i')
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    a,b,c=p.v[tri[:,0]],p.v[tri[:,1]],p.v[tri[:,2]]
    x,y,z=((a+b+c)/3.).T
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    front=gate(y,-.116,-.213)*gate(z,2.396,2.459)*gate(z,2.721,2.654)
    cheek=g(abs(x)-.117,.029)*g(z-2.508,.053)
    temple=g(abs(x)-.135,.027)*g(z-2.61,.056)
    brow=g(abs(x)-.063,.052)*g(z-2.65,.024)
    alar=g(x,.026)*g(z-2.545,.014)
    safe=gate(abs(x),.082,.105)+gate(z,2.606,2.631)+gate(z,2.532,2.544)*gate(z,2.561,2.552)
    weights=(front*sat(safe)*(.633*cheek+.462*temple+.37*brow+.18*alar)*area).astype('d')
    if weights.sum()<1.e-9:return
    rng=np.random.default_rng(45173)
    count=431
    indices=tri[rng.choice(len(tri),size=count,p=weights/weights.sum())]
    uv=rng.uniform(0.,1.,(count,2));uv=np.where(uv.sum(axis=1)[:,None]>1.,1.-uv,uv)
    bary=np.c_[uv,1.-uv.sum(axis=1)]
    radius=.000212+.000648*rng.uniform(0.,1.,count)**2.26
    taper=rng.uniform(.38,.73,count)
    aspect=1.02+.71*rng.uniform(0.,1.,count)**3.
    ring=np.array([-.25,.08,.63,1.11,1.54])[None,:,None,None]
    angle=(np.arange(7)[None,None,:,None]*(2.*pi/7.))
    def build(f):
        pts=T._sample(p,f)[indices]
        origin=(pts*bary[:,:,None]).sum(1)
        n=T._normal(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]))
        out=T._normal(origin-np.array([.0,-.095,2.536]))
        n=np.where((n*out).sum(1)[:,None]>=0.,n,-n)
        e=T._normal(np.cross(n,np.array([-.017,.0,1.])))
        u=np.cross(e,n)
        basis=np.cos(angle)*e[:,None,None,:]+np.sin(angle)*u[:,None,None,:]*aspect[:,None,None,None]
        layer=np.cos(ring)*basis+np.sin(ring)*n[:,None,None,:]*taper[:,None,None,None]
        return (origin[:,None,None,:]+radius[:,None,None,None]*layer).astype('f').reshape(-1,3)
    base=build(MID)
    index=np.arange(count*5*7,dtype='i').reshape(count,5,7)
    nxt=np.roll(index,-1,axis=2)
    faces=np.stack([index[:,:-1],index[:,1:],nxt[:,1:],nxt[:,:-1]],axis=3).reshape(-1,4)
    mat,bs=surface('condensation at the hairline',(.083,.097,.053),.173,.0,.57)
    bs.inputs['IOR'].default_value=1.336
    bs.inputs['Transmission Weight'].default_value=.796
    bs.inputs['Coat IOR'].default_value=1.34
    q=E.sheet(p,'Temple and cheek • salt droplets',base,faces.tolist(),mat)
    q.o.visible_shadow=False
    frames=[765,771,774,776,779,783,789,794,797,800,804,810,818,823,828,834,839]
    for i,f in enumerate(frames):
        if f==MID:continue
        lo=frames[i-1] if i else 764
        hi=frames[i+1] if i+1<len(frames) else 840
        E.correction(q,'Thunder • adhesion '+str(f),build(f)-base,[(lo,0.),(f,1.),(hi,0.)],.14)
    cast[1].append(q.o);report['droplets']=count


def arcswitch(s,col):
    # Inset glass and a pair of dark metal rails. The aperture is fixed to
    # the aisle when the camera sweeps past it. No camera parenting.
    from mathutils import Quaternion
    glass,p=surface('aged fluorescent',(.561,.631,.686),.258,.073)
    p.inputs['Emission Color'].default_value=(.881,.962,1.,1.)
    keys(p.inputs['Emission Strength'],'default_value',[(628,.0),(631,1.16),(635,3.36),(641,2.278),
           (644,.72),(646,.0),(677,.0),(681,1.836),(685,3.416),(687,2.627),(690,.681),(693,.0)])
    shade=surface('steel trough',(.049,.097,.112),.326,.558)[0]
    for frame,lo,hi,cx,cy,depth,angle,length,wide in [
            (635,628,646,1.299,.903,2.724,.666,1.337,.0451),
            (685,677,693,-1.354,-.221,3.411,.366,1.472,.0421)]:
        s.frame_set(frame);bpy.context.view_layer.update()
        cam=s.camera;matrix=cam.matrix_world.normalized()
        # Fixture aligned to the set's raked cable tray.
        q=matrix.to_quaternion()@Quaternion((0.,0.,1.),angle)
        pivot=matrix@V((cx,cy,-depth))
        for section in (0,1):
            cu=bpy.data.curves.new('12 / Grid-tied switch lamp '+str(frame),'CURVE')
            cu.dimensions='3D';cu.bevel_depth=wide*(.38 if section else 1.)
            cu.bevel_resolution=2;cu.use_fill_caps=True
            cu.materials.append(shade if section else glass)
            def tube(a,b):
                sp=cu.splines.new('POLY');sp.points.add(1)
                for i,p in enumerate((a,b)):sp.points[i].co=(*(pivot+q@V(p)),1.)
            a=length/2.
            if not section:tube((0.,-a,0.),(0.,a,0.))
            else:
                for sign in (-1,1):
                    tube((sign*wide*1.41,-a,-.011),(sign*wide*1.41,a,-.011))
                    tube((-.096,a*sign,.001),(.096,a*sign,.001))
                    tube((0.,a*sign,.0),(0.,a*sign,-.792))
                for i in range(8):
                    t=-a+length*(i+.5)/8.
                    tube((-.093,t,-.043),(.093,t,-.043))
            ob=bpy.data.objects.new(cu.name,cu);col.objects.link(ob);appearance(ob,lo,hi)
            ob.visible_diffuse=False

def relay(s,col):
    # A sealed metal trunk, recessed return fan and the row of old breaker
    # handles where the first drag line catches. Local +X is into the cabinet.
    enamel=surface('service kickplate',(.017,.031,.038),.388,.394)[0]
    green=surface('compressor housing',(.047,.073,.084),.354,.379)[0]
    hot=surface('polished handle',(.219,.314,.352),.216,.718)[0]
    rails=surface('channel stock',(.057,.096,.111),.329,.612)[0]
    shade=surface('baffles',(.002,.004,.005),.469,.12)[0]
    pale,bs=surface('return slot glass',(.232,.334,.414),.296,.214,.268)
    bs.inputs['Emission Color'].default_value=(.773,.912,.881,1)
    bs.inputs['Emission Strength'].default_value=.577
    positions=[];faces=[];mi=[]
    def box(x,y,z,w,d,h,k):
        i=len(positions)
        positions.extend([(x+a*w*.5,y+b*d*.5,z+c*h*.5) for a,b,c in
           [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
        faces.extend([tuple(i+n for n in q) for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
        mi.extend([k]*6)
    for i in range(5):
        y=-19.086-1.176*i
        x=1.423 if i<3 else 1.547
        box(x,y,.934,.268,1.169,1.851,0)
        box(x-.144,y,1.141,.032,1.157,1.397,1)
        box(x-.147,y,.202,.038,1.143,.363,0)
        box(x-.177,y,.048,.037,1.153,.022,3)
        box(x-.174,y,.413,.031,1.157,.017,3)
        box(x-.179,y-.572,.944,.052,.028,1.859,3)
    for j in range(3):
        y=-22.837-.089*j
        box(1.263,y,.151,.199,.088,.298,4)
        box(1.151,y,.15,.032,.073,.269,3)
        box(1.129,y,.191,.024,.029,.138,2)
        box(1.103,y,.239,.057,.052,.067,2)
        box(1.068,y,.215,.019,.017,.109,5)
        box(1.069,y,.271,.014,.048,.009,2)
    for y in (-22.569,-22.634,-22.723):
        box(1.28,y,.172,.191,.056,.33,4)
        box(1.18,y,.172,.016,.053,.317,0)
    for j in range(2):
        x=1.264-.081*j
        box(x,-22.463,.73,.06,.05,1.458,3)
        for i in range(11):box(x-.039,-22.463,.068+.133*i,.035,.048,.015,4)
    box(1.312,-22.73,.934,.127,.409,1.042,4)
    for i in range(14):box(1.237,-22.731,.482+.054*i,.044,.394,.021,3)
    me=bpy.data.meshes.new('13 / Voltage regulator • service access')
    me.from_pydata(positions,[],faces);me.update()
    for m in (enamel,green,hot,rails,shade,pale):me.materials.append(m)
    me.polygons.foreach_set('material_index',np.array(mi,'i'))
    o=bpy.data.objects.new(me.name,me);col.objects.link(o)
    mod=o.modifiers.new('Folded corners','BEVEL');mod.width=.0037;mod.segments=2
    appearance(o,711,764)
    # A torn, static portion of the net, hung between the return and door.
    silk,bs=surface('shredded tips',(.191,.222,.249),.269,.111,.298)
    bs.inputs['Emission Color'].default_value=(.369,.477,.491,1.)
    bs.inputs['Emission Strength'].default_value=.309
    tube=bpy.data.curves.new('13 / Service line • silk','CURVE');tube.dimensions='3D'
    tube.bevel_depth=.00314;tube.bevel_resolution=1;tube.materials.append(silk)
    anchors=[(1.156,-22.491,.537),(.894,-22.603,.686),(1.145,-22.799,.271),
             (1.204,-22.631,.418),(1.251,-22.948,.573),(1.38,-23.671,.669),
             (1.244,-22.242,.306),(1.256,-22.154,.748),(.98,-22.438,.431),
             (1.149,-21.751,.486),(1.304,-21.355,.625),(.886,-22.543,.856)]
    rng=np.random.default_rng(6182)
    for a,b,n in [(0,3,4),(0,1,2),(0,4,3),(2,3,2),(3,4,2),(4,5,3),(0,6,1),
                  (6,7,1),(6,8,2),(8,1,2),(8,11,3),(8,9,2),(9,10,3),(1,11,2),
                  (7,11,2),(8,3,2),(11,5,2),(7,5,1)]:
        start,end=V(anchors[a]),V(anchors[b])
        for j in range(n):
            sp=tube.splines.new('POLY');sp.points.add(15)
            phase=rng.uniform(0.,2.*pi);scale=rng.uniform(.241,1.019)
            for i,k in enumerate(sp.points):
                u=i/15.;t=phase+3.7*u
                drift=V((.018*cos(t),.015*sin(t),.018*sin(1.331*t)-.009))*sin(pi*u)
                v=start.lerp(end,u)+drift
                k.co=(*v,1.);k.radius=scale*(.432+.648*rng.random()**2+.294*abs(cos(3.45*t)))
    o=bpy.data.objects.new(tube.name,tube);col.objects.link(o);appearance(o,711,764)

def brass(col):
    # Copper sputter from a short. Hot particles leave a single three-
    # dimensional contact, fall under gravity, and cool at different rates.
    count=147;rng=np.random.default_rng(71653)
    source=np.array([[-1.648,-12.391,1.923]])+rng.normal(size=(count,3))*np.array([[.019,.037,.029]])
    speed=rng.normal(size=(count,3))*np.array([[1.61,2.59,2.78]])
    speed[:,0]=.014+abs(speed[:,0]);speed[:,2]+=.812
    birth=652.2+2.2*rng.normal(size=(count,1))
    life=rng.uniform(3.8,11.6,(count,1))
    radii=rng.uniform(.00121,.00317,(count,1))
    drag=rng.uniform(.0014,.0067,(count,1))
    gravity=np.array([[0.,0.,-9.806]])
    def positions(f):
        age=np.clip(f-birth,0.,life);t=age/24.
        bright=gate(f,birth-.72,birth+.84)*gate(age,life,life*.38)
        center=source+speed*t+.5*gravity*t*t
        vel=speed+t*gravity
        u=T._normal(np.cross(vel,np.array([.009,.006,1.])))
        v=T._normal(np.cross(u,vel))
        a=(.016+.984*bright)*(drag*vel)
        b=(.016+.984*bright)*radii
        return np.stack([center-a,center+b*u,center+b*v,center-b*u,center-b*v,center+a],1).astype('f').reshape(-1,3)
    faces=np.array([(0,1,2),(0,2,3),(0,3,4),(0,4,1),(5,2,1),(5,3,2),(5,4,3),(5,1,4)])
    faces=faces[None,:,:]+np.arange(count)[:,None,None]*6
    me=bpy.data.meshes.new('12 / Copper relay • incandescent spit')
    me.from_pydata(positions(645).tolist(),[],faces.reshape(-1,3).tolist());me.update()
    for i,(rgb,power) in enumerate([((1.,.197,.039),5.92),((1.,.376,.124),10.96),((1.,.692,.357),15.21)]):
        m,bs=surface('hot copper '+str(i),rgb,.267,.29)
        bs.inputs['Emission Color'].default_value=(*rgb,1.)
        bs.inputs['Emission Strength'].default_value=power
        me.materials.append(m)
    me.polygons.foreach_set('material_index',np.repeat(rng.choice(3,size=count,p=[.284,.533,.183]),8).astype('i'))
    o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.visible_shadow=False
    o.visible_diffuse=False;o.visible_glossy=False;appearance(o,645,669)
    o.shape_key_add(name='Basis',from_mix=False)
    for f in range(646,670):
        a=o.shape_key_add(name='Discharge • '+str(f),from_mix=False)
        a.data.foreach_set('co',positions(f).ravel())
        keys(a,'value',[(f-1,.0),(f,1.),(f+1,.0)])

def lace(s,col,cast,stats):
    # Flexible sheaths peeling apart just outside the web-shooter. The initial
    # three strands follow their original contacts; the lighter fibrils cling
    # to the actual pursuer and stretch between his elbows and chest.
    mat,bs=surface('collapsing strands',(.331,.437,.471),.192,.309,.364)
    bs.inputs['Emission Color'].default_value=(.532,.748,.811,1)
    bs.inputs['Emission Strength'].default_value=.466
    rng=np.random.default_rng(62206)
    rows=31;sides=4;t=np.linspace(0.,1.,rows)[None,:,None]
    theta=np.arange(sides)[None,None,:,None]*2.*pi/sides
    for start,stop,sd,n,r in [(633,645,-1,10,.00208),(649,660,1,9,.00198),
                               (682,694,1,15,.00252),(702,710,1,6,.00158)]:
        if start==682:
            # A second group catches on the ribs over the pursuer. The
            # web corner holds still while the shooter moves beneath it.
            y=cast[True].pose(687).at('Chest').y
            rail=np.array([(x,y+dy,3.056) for x,dy in
                   [(-.417,.223),(-.201,.342),(.238,.312),(.487,.187),(.644,-.123)]])
        phases=rng.uniform(-pi,pi,(n,1,1))
        radii=rng.uniform(.28,.954,(n,1,1))*r
        radii[0]=r*1.174
        fray=rng.uniform(.329,.956,(n,1,1))
        beads=rng.uniform(-1.,1.,(n,rows,1))
        begin=start+rng.uniform(-1.21,.637,(n,1,1))
        end=stop+rng.uniform(-1.57,.707,(n,1,1))
        def sample(f):
            hero=cast[False].pose(f);captor=cast[True].pose(f)
            arm=hero.at('Hand'+M.suf(sd));forearm=hero.at('Forearm'+M.suf(sd))
            A=np.array(arm.lerp(forearm,.088))
            joints=[captor.at(k) for k in ('UpperArm.L','Forearm.L','Chest','UpperArm.R','Forearm.R')]
            tips=np.array([joints[i%5].lerp(joints[(i+1)%5],.324) for i in range(n)])[:,None,:]
            if start==682:tips[-5:,0,:]=rail
            nose=A+(tips-A)*gate(f,begin-.77,begin+2.07)
            taut=gate(f,begin-.717,begin+1.41)*gate(f,end+.431,end-1.85)
            a=phases+t*(2.29+.082*(f-start))
            p=A+t*(nose-A)
            bend=fray*np.sin(pi*t)
            p[:,:,0:1]+=.067*bend*np.sin(a)+.003*bend*beads
            p[:,:,1:2]+=.092*bend*np.cos(.91*a)
            p[:,:,2:3]+=bend*(.11*np.cos(1.839*a)-.104*(1.-taut)-.018)
            axis=T._normal(np.gradient(p,axis=1))
            a1=T._normal(np.cross(axis,np.array([.019,.011,1.])))
            a2=T._normal(np.cross(axis,a1))
            r1=radii*(.019+.981*taut)*(.823+.288*beads+.867*np.maximum(beads,.0)**7)
            circ=a1[:,:,None,:]*np.cos(theta)+a2[:,:,None,:]*np.sin(theta)
            return (p[:,:,None,:]+r1[:,:,None,:]*circ).astype('f').reshape(-1,3)
        idx=np.arange(n*rows*sides,dtype='i').reshape(n,rows,sides);nxt=np.roll(idx,-1,axis=2)
        polys=np.stack([idx[:,:-1],nxt[:,:-1],nxt[:,1:],idx[:,1:]],axis=3).reshape(-1,4)
        me=bpy.data.meshes.new('12 / Launch • '+str(start))
        me.from_pydata(sample(start).tolist(),[],polys.tolist());me.update()
        me.polygons.foreach_set('use_smooth',np.ones(len(polys),dtype=bool));me.materials.append(mat)
        o=bpy.data.objects.new(me.name,me);col.objects.link(o)
        o.visible_shadow=False;appearance(o,start,stop)
        o.shape_key_add(name='Basis',from_mix=False)
        for f in range(start+1,stop+1):
            a=o.shape_key_add(name='Webbing '+str(f),from_mix=False)
            a.data.foreach_set('co',sample(f).ravel())
            keys(a,'value',[(f-1,.0),(f,1.),(f+1,.0)])
        stats['frays']=stats.get('frays',0)+n

def pursuer(s,col,cast):
    # Catch the oncoming fists with the far service light. Keep the spray
    # in the utility room separate from the beam on the advancing figure.
    targets=bpy.data.collections.new('12 / Gallery rim • pursuer only')
    for o in H._objects(s):
        key=T._identity(o)
        if key and key[0]=='live' and key[1] in ('body','head','hair','curl','claw','hand','nail','carpal','fold'):
            if o.name not in targets.objects:targets.objects.link(o)
    if not targets.objects:return
    def spot(f,tag,offset,target,size,width,c,show):
        s.frame_set(f);bpy.context.view_layer.update()
        cam=s.camera.matrix_world.normalized().copy()
        rig=cast[True].pose(f)
        p=cam.inverted_safe()@rig.at('Chest')
        o=card(s,col,12,tag,p+V(offset),p+V(target),size,.0,c,69,width)
        o.light_linking.receiver_collection=targets
        if hasattr(o.data,'volume_factor'):o.data.volume_factor=.0
        keys(o.data,'energy',show)
    cold=(.663,.864,1.)
    spot(641,'raking fist',(.626,.403,.874),(.126,.137,.237),.377,2.208,cold,
            [(636,.0),(639,6.4),(641,16.32),(644,12.8),(647,.0)])
    spot(653,'relay spill',(.663,.436,.936),(.211,.247,.123),.752,.554,(1.,.34,.077),
            [(644,.0),(649,7.67),(653,12.43),(656,11.67),(661,.0)])
    spot(688,'blind side',(-.934,.529,.825),(-.118,.032,.094),.327,1.893,cold,
            [(679,.0),(684,7.36),(688,10.12),(691,6.14),(695,.0)])

def instep(s,report):
    # The near instep is in the shadow of the calf and under the old doorway.
    # Carry that soft patch with the skin; metal on the floor can still reflect
    # the blue return. The keratin plate and the toe both sit in the same patch.
    patches={}
    for o in H._objects(s):
        if T._identity(o)!=('live','body') and 'Toenails' not in o.name:continue
        mat=o.active_material
        if not mat or not mat.use_nodes:continue
        p=E.at('foot',o,'Corridor',756,report)
        x,y,z=p.v.T
        tag='Thunder • plantar occlusion'
        mask=gate(z,.234,.117)*gate(y,-.083,-.204)
        if 'Toenails' in o.name:mask=np.ones_like(x)
        E.point(p,tag,mask)
        rig=next((m.object for m in o.modifiers if m.type=='ARMATURE' and m.object),None)
        if rig:
            bend=np.zeros_like(p.v)
            for side in ('.R','.L'):
                ankle=rig.data.bones['Foot'+side].head_local
                u=x-ankle.x;t=ankle.y-y
                on=gate(z,.189,.107)*gate(abs(u),.153,.113)
                tip=on*gate(t,.216,.312)
                flex=.097*(.74+.23*np.cos(135.*u))*tip
                bend[:,1]+=flex*(.065-z)
                bend[:,2]-=flex*np.maximum(t-.23,.0)
            E.correction(p,'Thunder • passing toes',bend,[(710,.0),(711,.41),(720,.71),
                (730,.05),(737,.67),(741,.94),(746,.11),(751,.35),(756,.0),(764,.0)],.009)
        patches[mat]=tag
    for mat,tag in patches.items():
        nt=mat.node_tree;bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not bs:continue
        y=min(n.location.y for n in nt.nodes)-320.
        def node(k,x,d=0.):
            n=nt.nodes.new('ShaderNode'+k);n.location=(x,y+d);n.label='Thunder • instep'
            return n
        a=node('Attribute',-1236);a.attribute_name=tag
        k=node('Math',-942);k.operation='MULTIPLY'
        nt.links.new(a.outputs['Fac'],k.inputs[0])
        keys(k.inputs[1],'default_value',[(710,.0),(711,.416),(733,.733),(740,.994),
              (748,.835),(756,.995),(764.45,.991),(764.55,.0)])
        for i,(label,gain) in enumerate([('Base Color',(.051,.092,.104,1.)),
                ('Specular IOR Level',(.163,.163,.163,1.)),('Coat Weight',(.176,.176,.176,1.))]):
            pin=bs.inputs[label]
            if not pin.is_linked and curves(nt,pin.path_from_id('default_value')):continue
            n=node('MixRGB',-451,-218*i);n.blend_type='MULTIPLY'
            nt.links.new(k.outputs[0],n.inputs[0]);n.inputs[2].default_value=gain
            if pin.is_linked:nt.links.new(pin.links[0].from_socket,n.inputs[1])
            elif label=='Base Color':n.inputs[1].default_value=pin.default_value
            else:n.inputs[1].default_value=(pin.default_value,)*3+(1.,)
            nt.links.new(n.outputs[0],pin)
    report['plantar_materials']=len(patches)

def skids(s,col,report):
    # Units 12–13 only. Work against the R3 FK action for the roll and retain
    # the original timing, including the heel/face camera cut.
    import roll as R
    from math import radians
    from mathutils import Quaternion
    banks={}
    def bank(o):
        if o not in banks:banks[o]=M.Tracks(o,s.frame_start,s.frame_end,{623,711,765})
        return banks[o]
    s.frame_set(653);bpy.context.view_layer.update()
    cast={};stats={'cord_samples':0}
    for o in s.objects:
        if o.type=='ARMATURE' and 'Head' in o.pose.bones:
            q=M.Rig(o,bank(o));assert not q.bad,q.bad
            cast[q.giant]=q
    lines=R.cables(bank)
    c12=s.camera
    s.frame_set(756);bpy.context.view_layer.update()
    c13=s.camera
    def cam(ob,f):return M.Camera(ob,bank(ob),bank(ob.data),f)
    turn=[(623,-.6,-.7,.0,1.023),(626,0.,1.,0.,1.),(631,7.,4.,-3.,.926),
          (635,-23.,-3.,-4.,.839),(638,-6.,-4.,-3.,.916),(641,.0,2.,-.9,1.045),
          (646,-2.,-3.,-3.,.984),(650,-1.,-6.,-9.,.951),(653,-5.,9.,-21.,.988),
          (657,1.,-9.,-6.,.97),(661,5.,-8.,2.,.977),(665,4.,.0,9.,.87),
          (669,18.,6.,6.,.881),(674,15.,11.,3.,.921),(681,1.,13.,-3.,.97),
          (685,-7.,8.,-.3,1.057),(689,-24.,19.,-.5,1.026),(693,-15.,15.,-1.,1.024),
          (699,-2.,2.,-2.,.997),(704,7.,-1.,-8.,.939),(707,18.,-4.,-12.,.906),(710,4.,2.,-5.,.948)]
    focus12=[]
    for f in range(623,711):
        c=cam(c12,f);sp=cast[False].pose(f)
        x,y,roll,z=ramp(f,turn)
        if f>625:R.orbit(c,sp.at('Pelvis'),x,y,roll,0.,0.,z)
        w=M.beat(f,628,634,635,641)
        finish=M.beat(f,699,706,708,713)
        tumble=M.beat(f,685,689,691,698)
        coil=M.beat(f,681,684,685,688)
        if lines and w+tumble+finish+coil>1.e-5:
            waist=sp.at('Pelvis')
            def place(pos):
                return R.safe(waist+c.q@V(pos),.139)
            def reach(sd,leg,goal,pole,u):
                sp.ik(sd,leg,place(goal),place(pole),u,rebuild=True)
            if w:
                spine=sp.skull()-waist
                axis=c.q@V((.847,.146,-.19))
                q=M.align(spine,axis)
                sp.rotate('Pelvis',q@sp.rot('Pelvis'),w)
                R.steer(sp,'Head',-M.Y,c.p-sp.skull(),w*.873,63.)
                reach(-1,False,(-.625,.514,-.093),(-.21,.534,-.097),w)
                reach(1,False,(.487,-.31,.164),(.716,-.092,-.111),w)
                reach(-1,True,(-.79,-.002,-.034),(-.454,.227,.391),w)
                reach(1,True,(-.067,-.379,-.012),(-.119,-.147,.509),w)
            if coil:
                axis=sp.at('Hand.L')-sp.at('Forearm.L')
                R.glove(sp,1,axis,c.q@V((-.641,.044,-.741)),.15,coil,9.37)
                sp.fingers(1,(.072,.859,.836,.092,.307),10.16,coil)
                R.steer(sp,'Head',-M.Y,c.p-sp.skull(),coil*.71,34.)
            if tumble:
                # A back-first half-rotation through the second launch. The
                # near palm reaches up as the far leg swings past the rail.
                w2=tumble
                B=R.basis(c.q@V((.823,.192,-.143)),c.q@V((-.172,.961,.163)))
                old={b:sp.rot(b) for b in ('Pelvis','Spine','Chest','Neck','Head')}
                for b,q in [('Pelvis',B@M.R(8.,12.,-2.4)),('Spine',B@M.R(3.,5.,-1.)),
                            ('Chest',B@M.R(0.,-3.,1.)),('Neck',B@M.R(9.,-14.,.6)),
                            ('Head',B@M.R(13.,-21.,-3.))]:
                    sp.rotate(b,old[b].slerp(q,w2))
                reach(-1,True,(-.848,-.068,.139),(-.418,.472,.052),w2)
                reach(1,True,(-.802,-.052,-.256),(-.386,.283,-.246),w2)
                R.reach(sp,c,1,(-.135,.382,-.017),(.101,.146,.14),.147,w2,
                        (-.117,.957,-.136),(-.527,.193,-.849))
                sp.fingers(1,(.064,.859,.822,.088,.263),9.9,w2)
                R.reach(sp,c,-1,(.521,-.398,.185),(.221,-.348,.126),.18,w2)
                R.steer(sp,'Head',-M.Y,c.p-sp.skull(),w2*.21,43.)
            if finish:
                reach(1,True,(.54,.086,.19),(.378,.413,.327),finish*.977)
                reach(-1,True,(.172,-.309,.229),(-.223,.01,.488),finish*.929)
                R.reach(sp,c,-1,(-.146,-.037,.676),(-.223,-.214,.321),.142,finish,
                        (-.217,.162,.873),(-.454,.906,.115))
                sp.fingers(-1,(.036,.86,.79,.048,.288),11.,finish)
                R.reach(sp,c,1,(.087,.198,.097),(.287,.233,-.265),.463,finish*.985)
                sp.rotate('Head',sp.rot('Head')@M.R(-9.,-2.,4.),finish*.721)
                R.steer(sp,'Head',-M.Y,c.p-sp.skull(),finish*.89,51.)
            if sp.dirty:
                sp.write()
                R.cordwork(f,sp,lines,stats)
        focal=c.uv(sp.skull().lerp(sp.at('Pelvis'),.37))
        if focal:focus12.append((f,max(.81,focal.z)))
    if focus12:
        optics=c12.data.dof;optics.use_dof=True;optics.focus_object=None
        keys(optics,'focus_distance',focus12)
        keys(optics,'aperture_fstop',[(623,1.58),(635,2.09),(641,1.23),(653,2.17),(665,1.47),(689,1.25),(707,1.071)])
    delta={};focus13=[]
    for f in range(711,765):
        c=cam(c13,f);h=cast[True].pose(f)
        x,y,z=ramp(f,[(711,-35.,12.,1.21),(718,-9.,5.,1.047),(725,19.,-9.,1.013),
                     (734,49.,-12.,1.053),(741,74.,-17.,1.068),(746,24.,-15.,1.015),
                     (751,-7.,-7.,.987),(756,-13.,-5.,.951),(764,-13.,-5.,.958)])
        R.orbit(c,h.end('Foot.R'),x,y,0.,0.,0.,z)
        focal=c.uv(h.at('Foot.R').lerp(h.at('Foot.L'),.517))
        if focal:focus13.append((f,max(.76,focal.z)))
        for sd in (-1,1):
            suffix=M.suf(sd);foot='Foot'+suffix;shin='Shin'+suffix
            ankle=h.at(foot);knee=h.at(shin);old=h.rot(foot)
            press=M.ease(f,741 if sd<0 else 751,754 if sd<0 else 756)
            if sd>0:press*=1.-.65*M.ease(f,756,764)
            lift=M.beat(f,733,740,743,749) if sd>0 else 0.
            swing=M.beat(f,732,739,742,748) if sd<0 else 0.
            if press+lift+swing>.00001:
                # Roll around the ball of the foot. The opposite end of the
                # web stays on its panel; transfer only ankle and knee motion.
                q=old@Quaternion(M.X,radians((3.24 if sd<0 else 9.12)*press+lift*25.16))
                if sd<0:q=Quaternion(M.Z,radians(21.77*press))@q
                toe=V((0.,-.349,-.128))*h.world.to_scale().x
                target=ankle+(old@toe)-(q@toe)
                target.z=max(.123,target.z-.001*press)
                if swing:
                    # Swing the passing foot below the planted knee; the heel
                    # clears the floor by a few cm before it catches the line.
                    airborne=ankle+c.q@V((-.193,.0,.058))
                    airborne.z=.246*h.world.to_scale().x
                    q=q.slerp(M.R(-2.8,17.31,-.73),swing)
                    target=target.lerp(airborne,swing)
                h.ik(sd,True,target,knee+V((.017*sd,-.027,.009))*press,1.,rebuild=False)
                h.rotate(foot,q)
            delta[f,'ankle'+suffix]=h.at(foot)-ankle
            delta[f,'knee'+suffix]=h.at(shin)-knee
        if h.dirty:h.write()
    for ob in list(bpy.data.objects):
        if ob.type!='CURVE' or not ob.name.startswith('Drag .') or not ob.data.splines:continue
        site=re.sub(r'\.\d+$','',ob.name.split('•')[-1].strip())
        if (755,site) not in delta:continue
        pts=ob.data.splines[0].points;tr=bank(ob.data)
        if not tr.ok or not tr.action:continue
        for i,pt in enumerate(pts):
            path=pt.path_from_id('co')
            for f in range(732,765):
                old=tr.read(path,f,pt.co)
                tr.push(path,f,(*(V(old[:3])+delta[f,site]*(1.-i/max(1,len(pts)-1))),old[3]),pt.co)
    if focus13:
        optics=c13.data.dof;optics.use_dof=True;optics.focus_object=None
        keys(optics,'focus_distance',focus13)
        keys(optics,'aperture_fstop',[(711,2.41),(729,2.71),(741,2.647),(756,3.43),(764,3.37)])
    stats['motion_channels']=sum(tr.commit() for tr in banks.values())
    stats['max_cord_mm']=.0
    for f in (*range(629,641),*range(682,698),*range(700,711)):
        R.cordwork(f,cast[False].pose(f),lines,stats,verify=True)
    s.frame_set(653);bpy.context.view_layer.update()
    # The doors should read as enamel in ambient light, not a bright rail
    # pattern over the turning stunt. Warm response at the electrical short.
    for m in list(bpy.data.materials):
        if m.name.startswith(('Stone • blue basalt','Inset • walkway','Mineral • grout','Concrete • smoke')) and m.use_nodes:
            shade(m,(.154,.19,.211),{'Specular IOR Level':.238,'Metallic':.464})
            for n in m.node_tree.nodes:
                if n.type=='VALUE' and n.label=='Thunder • cut guard':
                    keys(n.outputs[0],'default_value',[(623,.0),(654,.0),(659,.168),(664,.83),
                         (666,.882),(672,.367),(680,.01),(690,.312),(707,.418),(710,.311),(711,.0),
                         (764.55,.0),(839.45,.0)])
        if m.name.startswith('H2   /   Nail') and m.use_nodes:
            shade(m,(.161,.218,.238),{'Specular IOR Level':.26,'Coat Weight':.197})
            for n in m.node_tree.nodes:
                if n.type=='VALUE' and n.label=='Thunder • cut guard':
                    keys(n.outputs[0],'default_value',[(710,.0),(711,.853),(740,.991),(755,.996),
                        (764.45,.983),(764.55,.122),(839.45,.191)])
        if m.name.startswith('R2 · S / ') and m.use_nodes:
            shade(m,(.046,.109,.177),{'Specular IOR Level':.286,'Coat Weight':.497})
            for n in m.node_tree.nodes:
                if n.type=='VALUE' and n.label=='Thunder • cut guard':
                    keys(n.outputs[0],'default_value',[(623,.44),(629,.58),(635,.657),(641,.997),
                         (647,.756),(653,.376),(665,.638),(684,.429),(689,.453),(699,.429),(707,.482),
                         (710,.628),(711,.0),(764.55,.0),(839.45,.0)])
        if m.name.startswith(('Switchgear •','Electrical enamel','Housing • Bakelite')) and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=='VALUE' and n.label=='Thunder • cut guard':
                    keys(n.outputs[0],'default_value',[(623,.53),(634,.623),(641,.581),(653,.174),
                        (661,.897),(666,.995),(675,.852),(685,.918),(706,.973),(711,.798),(764.45,.799)])
    for o in list(bpy.data.objects):
        if o.name=='Scattered chips' and not curves(o,'hide_render'):
            for k in ('hide_render','hide_viewport'):
                keys(o,k,[(710,False),(711,True),(764,True),(765,False)])
        if o.type=='LIGHT' and o.name.startswith(('Light pool','Upper edge','Door return')):
            chans=curves(o.data,'energy')
            if chans:
                attenuate(chans,.47,658.,673.)
                for ch in chans:
                    mod=ch.modifiers[-1]
                    if hasattr(mod,'blend_in'):
                        mod.blend_in=5.;mod.blend_out=5.
            else:
                val=o.data.energy
                keys(o.data,'energy',[(658,val),(663,.47*val),(667,.47*val),(673,val)])
        if o.type=='LIGHT' and 'Gallery • under boot' in o.name:
            light_cut_range(o,.081,710.55,764.45)
        if o.type=='CURVE' and o.active_material and 'milk glass' in o.active_material.name.lower():
            a=curves(o.data,'bevel_depth')
            if a:
                attenuate(a,.462,710.55,764.45)
                if 'Cast ' not in o.name:attenuate(a,.583,686.,710.49)
            elif 'Cast ' not in o.name:
                v=o.data.bevel_depth
                keys(o.data,'bevel_depth',[(623,v),(683,v),(696,v*.784),(707,v*.437),(724,v*.419),
                        (756,v*.511),(764.45,v*.537),(764.55,v)])
    # Physically positioned, shuttered lamp housings and intersecting gases.
    def unit(frame,n,name,origin,target,sz,colr,spread,ratio,values):
        s.frame_set(frame);bpy.context.view_layer.update()
        ob=card(s,col,n,'Skid • '+name,origin,target,sz,values[0][1],colr,spread,ratio)
        keys(ob.data,'energy',values)
    cool=(.652,.831,1.);white=(.891,.967,1.)
    unit(635,12,'tube on landing',(1.071,1.113,-2.644),(.217,.049,-2.021),.828,white,80,1.514,
        [(623,0.),(630,6.34),(635,38.7),(639,15.4),(643,1.61),(648,0.)])
    unit(641,12,'glass slit / flash',(-1.024,-.042,-3.688),(-.328,.002,-2.839),.741,cool,71,.518,
        [(628,0.),(636,14.61),(641,19.21),(644,5.16),(648,0.)])
    unit(653,12,'copper overload',(1.283,-.197,-3.418),(-.329,.224,-5.19),1.636,(1.,.32,.115),105,1.15,
        [(638,0.),(645,6.31),(650,98.64),(653,173.16),(655,96.17),(659,18.35),(664,0.)])
    unit(653,12,'overhead reflection',(-1.907,.496,-2.478),(-.625,.469,-4.295),1.251,(1.,.435,.21),98,1.52,
        [(644,0.),(649,38.22),(653,116.66),(655,69.91),(658,11.76),(662,0.)])
    unit(685,12,'broken doors',(-1.042,-.313,-2.436),(.148,-.021,-2.881),.607,cool,79,.463,
        [(674,0.),(680,3.47),(685,28.51),(689,8.428),(693,2.57),(697,0.)])
    unit(707,12,'rushing edge',(-1.427,.491,-3.351),(-.074,-.061,-2.846),.714,cool,77,1.641,
        [(697,0.),(704,10.67),(707,9.45),(710,8.27)])
    unit(756,13,'back of shin',(.983,.58,-2.144),(.435,.126,-1.758),.161,white,52,2.891,
        [(711,.147),(738,.502),(744,1.376),(752,1.58),(756,1.633),(764,1.629)])
    unit(756,13,'calf return',(.084,.729,-1.721),(-.182,.223,-1.237),.223,(.722,.843,.783),64,.416,
        [(711,.084),(736,.266),(745,.319),(756,.422),(764,.396)])
    unit(756,13,'blue floor',(.22,.557,-2.428),(.046,-.196,-1.457),1.215,(.452,.739,.917),57,1.168,
        [(711,.157),(735,.711),(741,1.297),(756,1.817),(764,1.774)])
    unit(756,13,'heel / hard return',(.533,.543,-2.491),(.417,-.166,-1.493),.127,(.592,.817,.951),49,.514,
        [(711,.0),(734,.018),(741,.213),(748,.27),(756,.564),(764,.496)])
    instep(s,report)
    pursuer(s,col,cast)
    lace(s,col,cast,stats)
    arcswitch(s,col)
    relay(s,col)
    brass(col)
    skid_haze(s,col)
    stats['plumes']=sum(o.type=='MESH' and o.name.startswith('12–13 / ') for o in col.objects)
    report['skids']=stats
    s.frame_set(MID);bpy.context.view_layer.update()

def attenuate(actions,factor,lo,hi):
    for c in actions:
        mod=c.modifiers.new('GENERATOR');mod.use_additive=False
        mod.poly_order=1;mod.coefficients=(0.,0.)
        mod.use_influence=True;mod.influence=1.-factor
        mod.use_restricted_range=True;mod.frame_end=hi;mod.frame_start=lo

def light_cut_range(o,factor,lo,hi):
    a=curves(o.data,'energy')
    if a:attenuate(a,factor,lo,hi)
    else:
        v=o.data.energy
        keys(o.data,'energy',[(lo-.1,v),(lo,v*factor),(hi,v*factor),(hi+.1,v)])

def skid_haze(s,col):
    src=next((o for o in s.objects if o.type=='MESH' and o.name.startswith('S14 | Rupture • 2')),None)
    if not src:return
    def cloud(tag,f,lo,hi,pos,radius,tone,density,gain,drift):
        s.frame_set(f);bpy.context.view_layer.update()
        c=s.camera.matrix_world.normalized().copy()
        m=src.active_material.copy();nt=m.node_tree;nt.animation_data_clear()
        fog=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
        power=fog.inputs['Emission Strength'].links[0].from_node.inputs[1]
        fog.inputs['Density'].links[0].from_node.inputs[1].default_value=density
        fog.inputs['Emission Color'].default_value=(*tone,1.)
        if tag in ('switch room','relay flash','bank short','casing plume','return duct'):
            fog.inputs['Color'].default_value=(.027,.035,.039,1.)
        noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
        noise.inputs['Scale'].default_value=5.793
        wind=noise.inputs[0].links[0].from_node.inputs[1]
        keys(wind,'default_value',[(lo,(1.261,.332,.73)),(hi,(1.387,.402,.488))])
        m.name='12–13 / '+tag
        me=src.data.copy();me.name=m.name;me.materials[0]=m
        o=bpy.data.objects.new(m.name,me);col.objects.link(o)
        o.rotation_euler=c.to_euler();o.display_type='WIRE'
        o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
        keys(o,'location',[(t,c@(V(pos)+V(drift)*((t-f)/(hi-lo)))) for t in (lo,hi)])
        keys(o,'scale',[(lo,V(radius)*.85),(f,radius),(hi,V(radius)*1.18)])
        keys(power,'default_value',gain)
        keys(fog.inputs['Density'].links[0].from_node.inputs[1],'default_value',
            [(lo,0.),(lo+2,density),(hi-2,density),(hi,0.)])
        appearance(o,lo,hi)
    glacial=(.57,.836,.932)
    cloud('casing plume',635,628,647,(-1.538,.249,-2.469),(.928,1.746,.772),(.738,.917,.975),5.13,
          [(628,.0),(632,.87),(635,2.853),(639,1.141),(644,.427),(647,.0)],(.203,.37,-.273))
    cloud('return duct',641,635,648,(-1.479,-.351,-2.391),(.813,1.717,.735),(.718,.876,.924),6.77,
          [(635,.0),(638,.36),(641,2.351),(645,.612),(648,.0)],(.218,.416,-.107))
    cloud('first backdraft',635,626,646,(-.583,.154,-3.894),(2.314,1.761,1.43),glacial,4.12,
          [(626,.0),(631,.714),(635,1.462),(641,1.158),(646,0.)],(-.311,.432,-.07))
    cloud('bank short',641,635,647,(-.794,-.103,-3.719),(1.387,1.313,.934),(.614,.842,.901),2.86,
          [(635,.0),(639,.324),(641,.866),(644,.332),(647,.0)],(-.117,.266,-.09))
    cloud('relay flash',653,642,663,(.369,-.026,-3.874),(2.112,1.694,1.166),(1.,.263,.089),1.03,
          [(642,0.),(648,.124),(653,.341),(655,.211),(660,.037),(663,0.)],(-.23,.28,-.04))
    cloud('switch room',653,643,663,(-.533,-.623,-7.27),(1.53,1.123,1.132),(.675,.851,.872),2.123,
          [(643,0.),(650,.391),(653,.642),(657,.286),(663,0.)],(-.03,.479,-.24))
    cloud('last short',665,658,674,(-.597,.146,-4.634),(1.247,1.128,.916),(.663,.872,.917),6.17,
          [(658,.0),(661,.859),(665,1.476),(669,.846),(674,.0)],(.18,.427,-.06))
    cloud('torn shutter',685,673,698,(.257,.067,-3.448),(2.478,1.898,1.263),glacial,3.436,
          [(673,.0),(681,.237),(685,.364),(689,.125),(696,.199),(698,.0)],(.172,.535,-.021))
    cloud('vent wash',707,695,710,(-1.946,-.017,-2.441),(1.334,2.047,1.032),(.788,.913,.949),6.281,
          [(695,0.),(701,.331),(707,2.646),(710,1.468)],(.083,.623,.043))
    cloud('impact wash',756,711,764,(.181,.236,-2.586),(1.793,1.626,.814),(.499,.72,.793),3.247,
          [(711,.013),(714,.103),(725,.093),(741,.123),(756,.129),(764,.109)],(-.074,.397,.031))


def apply(s,ctx):
    if ctx['take']!='Corridor' or s.get(STAMP):return {}
    f=s.frame_current;sub=s.frame_subframe
    report={'keys':Counter(),'samples':0}
    try:
        s.frame_set(MID);bpy.context.view_layer.update()
        col=bpy.data.collections.new('19  /  Thunder  •  pressure release');s.collection.children.link(col)
        cast=portrait(s,report)
        torso(s,report)
        droplets(s,cast,report)
        marks=blocking(s,col,cast[0],report)
        cabinet(s,col)
        silk=draw_silk(s,col,marks,report)
        mist(s,col,report)
        veil(s,col,report)
        illuminate(s,col,cast,marks,silk,report)
        skids(s,col,report)
        report['keys']=dict(report['keys'])
        report['lights']=sum(o.type=='LIGHT' for o in col.objects)
        report['geometry']=sum(o.type in ('MESH','CURVE') for o in col.objects)
        s[STAMP]='Skids / break at the elbow • F623–839'
        print('THUNDER',report,flush=True)
        return report
    finally:
        s.frame_set(f,subframe=sub);bpy.context.view_layer.update()
