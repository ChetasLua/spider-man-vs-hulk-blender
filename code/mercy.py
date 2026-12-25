"""Mercy • secondary portrait polish. Works entirely on the physical portrait
geometry and its existing performance. Local relief is expressed in intervals
of the original bust, then converted back to object coordinates as shape keys.
No images, no camera mapping, no frame handlers.
"""
import bpy, math, numpy as np
from collections import Counter
from types import SimpleNamespace
import anatomy_hulk as H
import titan
from express import read,write
from pore import _mouth
from anatomy_hulk import gate,g,ellipse,sat,mix,mul,_volume,_anatomical,_field
from keyring import card,scale
from lab import blocks
from mathutils import Vector

def portrait(p):
    # A last, asymmetric contraction down from the bridge, with a soft
    # secondary roll under the eye carried by the lower lid rather than the pupil.
    x,y,z=_anatomical(p)
    face=gate(z,67.,136.)
    def E(u,v,a,b,k=0.):return ellipse(x,y,u,v,a,b,k)
    a=_field(x,y,z,6.18,21355)
    w=_field(x,y,z,2.672,2121)
    v=_field(x,y,z,22.99,428)
    broad=E(472,190,208,239)
    peak=E(502.,217.,31.47,23.09,.067)
    bridge=E(502.,172.,35.,61.)
    nostril=E(454.,237.,19.,7.12,.281)+.98*E(537.4,238.,15.,6.14,-.223)
    tip=E(493.,231.,21.,19.,.1)
    wing=E(448.,224.,21.,23.,.211)+E(544.,224.,21.,23.,-.176)
    line=E(474.,246.,37.,11.,.265)+.78*E(522.,244.,24.,9.26,-.28)
    alar=E(462,222,29.,16.,.113)+.782*E(534.,219.,19.,16.,-.11)
    nost=E(455.,238.,24.,14.,.21)+E(537.,239.,21.,13.,-.22)
    sept=E(492.,245.,20.,13.,-.05)
    # Broadening the base slightly and burying the nostril underside in the turn.
    dx=.104*(x-492.)*peak-.094*(x-495.)*nost+2.67*tip+1.84*bridge
    dy=3.15*nost+2.723*wing+.49*bridge+2.04*line-.74*tip+1.48*sept
    dz=(16.71*nostril-1.89*nost+9.82*peak+4.07*tip+7.88*alar+4.165*wing
        -2.95*line+2.37*bridge+.783*a*broad+.176*w)
    glab=E(502,94,62,53)
    brow=E(406,99,77,46,.135)+1.11*E(575,113,72,41,-.133)
    inside=E(456,109,46,39,.086)+E(537,112,36,40,.193)
    arc=E(428.,127.,64,19,.136)+E(562.,139.,61.,21.,-.2)
    # Keep the real eyelid closure and lashes, out of the secondary lift.
    gap=E(388.,144.,50.,11.,.104)+E(582.,161.,46.,10.4,.127)
    gate_eye=1.-sat(2.05*gap)
    side=E(349.,185.,72.,52.,-.086)+1.21*E(614.,211.,61.,59.,.227)
    browline=np.zeros_like(x);root=browline.copy();pouch=browline.copy();crease=browline.copy();crease2=browline.copy()
    for i,(xx,yy,sign) in enumerate(((389.,143.4,-1.),(582.,161.,1.))):
        s=(x-xx)*sign
        h=y-yy-(x-xx)*.103+.012*s*s/3.47+.681*a
        band=g(s+3.8,60.)
        root+=g(s-1.,68.)*g(h+33.,19.)
        pouch+=g(s-4.,48.)*g(h-15.8-.024*s,7.66)
        crease+=band*g(h-26.8-.021*s,4.47)
        crease2+=band*g(h-32.8-.056*s,2.77)
        browline+=g(s+7.,61.)*g(h+17.7-.017*s,5.6)
        for k,sl in enumerate((-.012,.147,.256)):
            crease+=gate(s,31,63)*g(s-60.,27.)*g(h-4.7-k*5.2-sl*(s-50.),1.9)*.63
    keel=(g(x-467.+.123*(y-87.)+.57*a,7.)+g(x-518.-.18*(y-89.)+.57*w,6.7))*g(y-86.,53.)
    dx+=gate_eye*(-.052*(x-501.)*inside+.53*v*pouch+.49*keel)
    dy+=gate_eye*(1.359*root-.41*arc+.866*inside-.98*pouch+.47*crease+.36*side)
    dz+=gate_eye*(2.85*brow+2.43*arc+2.516*inside+3.82*pouch-2.98*crease
         -.79*crease2-1.06*browline+2.78*side-2.97*keel+1.32*root)
    # Soft folding between the mouth and the alar shelf. Vary left and right
    # to keep the concerted clench from reading as a grin or a symmetric mask.
    t1=x-H._smooth_curve(y,[159,180,211,256,332,383],[473,431,402,361,310,294])
    t2=x-H._smooth_curve(y,[151,185,217,254,335,391],[517,547,561,585,615,623])
    fall=gate(y,160.,204.)*g(y-257.,88.)
    ridge=fall*(g(t1+9.+a,15.8)+.83*g(t2-9.-1.26*a,12.3))
    valley=fall*(g(t1+.716*a,4.69)+.96*g(t2-.76*a,4.418))
    lo=E(389.,333.,50.,43.,.31)+E(556.,333.,43.,51.,-.3)
    jaw=E(289,389,70,97,-.618)
    rim=E(619,352,49,119,.269)
    dy+=2.4*ridge-.97*valley+1.09*lo
    dz+=3.47*ridge-2.53*valley+1.87*lo+3.23*rim
    dx+=4.22*jaw-2.71*rim
    upper,lower=_mouth(x)
    mouth=g(x-473.,125.)*g(y-377.,48.)
    oral=gate(x,331.,378.)*gate(x,608.,557.)
    coat=g(y-lower-9.6,12.7)*oral
    upper_pad=g(y-upper+7.2,12.6)*oral
    edges=E(362.,369.,38.,28.,.059)+.79*E(570.,371.,36.,24.,-.214)
    sidepad=g(x-570.,41.)*g(y-lower-9.,14.)
    # Distinct compression at the molars, lower lip crosses slightly.
    track=(1.61*np.sin(.71*x-.007*y+.35*a)+.58*np.sin(.342*x+.31*v))*(coat+.52*upper_pad)
    dx+=-.059*(x-471.)*mouth+1.33*coat+1.847*sidepad
    dy+=10.98*edges+1.84*sidepad+.53*coat+.677*upper_pad-.01*track
    dz+=5.39*coat+1.375*upper_pad-2.06*edges+.295*track+1.36*g(y-lower-17.,12.)*oral
    if p.n==414*487:
        up_skin=titan._sample(p)
        Y=(195.-250.*up_skin[:,1]).reshape(414,487)
        W=np.ones_like(Y)
        fair=titan._knit_grid(Y,W,4,1)-Y
        dz+=np.clip(fair.ravel(),-6.,6.)*sat(1.28*coat+1.14*upper_pad)
    compress=g(y-209.,73.)*g(x-493.,85.)*gate_eye
    dx-=1.13*tip+.062*(x-486.)*mouth
    dy+=-6.96*compress+2.27*ridge+1.28*bridge+.87*valley
    # Separate the mass of the orbital ridge from the eyebrow. Restore overhang.
    wingbone=E(592,129,82.,33.,-.117);shell=E(399.,104.,81.,43.,.142)
    dy+=gate_eye*(-6.02*wingbone-4.6*shell+1.22*pouch)
    dz+=gate_eye*(7.13*wingbone+6.24*shell+2.99*glab-2.76*keel)
    # The inner lower lip rides forward when the jaw relaxes. Maintain its
    # weight through the reveal, flatten the line on the outside of the mouth.
    cupid=E(470,374,63.,28.)*oral
    pad2=g(y-lower-21.,10.8)*oral
    outer=E(353,375,20,20)+E(583,374,19.,23.)
    dy+=-4.38*outer+.64*cupid+1.69*pad2-1.91*coat-5.32*compress
    dz+=3.93*pad2+3.74*coat+1.33*upper_pad-.83*cupid-2.21*outer+1.04*ridge
    dy+=-.6*gate_eye*arc+2.04*tip
    dx+=1.13*sept+.093*(x-494.)*wing+.027*(x-504.)*bridge
    # Shape the brow as it meets the new bony outer rim, break the crease.
    dy+=gate_eye*(2.12*arc-1.61*wingbone-2.34*inside)
    dz+=gate_eye*(4.27*arc+3.67*shell+3.98*wingbone+1.03*root-1.91*crease)
    if p.take=='Resolve':
        dy+=-1.91*coat-.34*mouth+2.21*upper_pad
        dx+=.061*(x-472.)*mouth
    # Jaw wraps around the outside of both molars. A shortened central
    # plane under the chin carries a separate, fleshy lower lip.
    chin=E(460.,450.,145.,62.)
    hinge=gate(y,253.,392.)*gate(y,573.,497.)*g(x-459.,228.)
    wedge=gate(y,292.,419.)*(E(308.,389.,83.,133.)+E(616.,375.,75.,134.))
    compress_top=E(472.,367.,95.,12.,.03)
    middle=g(x-471.,103.)
    L=g(y-lower-17.5,18.8)*middle
    dx+=.073*(x-464.)*hinge+.043*(x-453.)*wedge
    dy+=(-10.15*chin+1.01*compress_top-2.38*L-gate(y,351,403)*2.247*middle+
         5.43*edges-2.218*sidepad)
    if p.take=='Resolve':
        dx+=.052*(x-465.)*wedge+.015*(x-472.)*mouth
        dy+=-2.48*middle*coat+3.73*upper_pad
    dz+=2.53*chin+5.24*wedge+1.47*L-6.83*g(y-lower-34.,8.32)*middle+1.27*compress_top
    # Nose continues into its base without a planar underside.
    dx+=2.39*peak+4.29*tip+1.313*line
    dz+=3.04*peak+5.79*tip+5.48*sept-2.138*alar+4.09*line-2.36*valley
    dy+=5.21*wing+4.36*sept-1.09*peak
    # The vermilion is much darker than the chin in the sky light. Release 
    # its inside edge against the bar of the upper teeth, not the vertical jaw.
    hanging=gate(lower-upper,1.,18.)*g(y-lower-2.,12.7)
    outside=gate(y,290.,379.)*gate(y,466.,418.)*g(x-470.,143.)
    top=g(y-upper+2.6,10.61)*oral
    v_line=(.87*np.sin(1.62*x+.28*v+.038*y)+.53*np.sin(x*.82-.066*y+.447*a))*g(x-469.,103.)
    if p.take=='Resolve':
        dy+=5.42*hanging-2.87*top-1.25*coat+2.39*sidepad-1.23*cupid-1.62*upper_pad
        dx+=2.18*outside-.117*(x-471.)*mouth
    else:
        dy+=2.93*hanging-1.25*top+.853*coat
        dx+=2.68*outside-.051*(x-472.)*mouth
    dz+=.81*v_line*(coat+.617*top)+.29*a*(side+wingbone)-2.17*g(y-lower-.8,3.3)*oral
    dy+=2.23*(upper_pad+coat)*(x-468.)/110.
    # Compression around the canine and a short, irregular rim at the jaw.
    asym=E(384,370,44,37,.14) - E(552,374,41,39,-.24)
    dy+=(-1.92 if p.take=='Resolve' else -.854)*asym+1.31*edges+.117*track
    dz+=4.81*wing+2.24*bridge+1.57*peak-1.22*line-.096*track+2.97*glab
    delta=mul(_volume(dx,dy,dz),face)
    titan._key(p,'84  Restraint | alar shelf, zygoma, lid rim',delta,limit=.118)
    if p.take=='Snarl':
        # Isometric strain at the two inner brow heads, relaxing after F3164.
        shift=mul(_volume(-.045*(x-497.)*inside,-.833*pouch+1.241*inside,1.84*inside-.724*crease+1.526*ridge),face*gate_eye)
        titan._key(p,'85  The decision',shift,[(3132,.41),(3137,.72),(3145,1.),(3152,.91),(3161,.77),(3173,.27),(3187,.03)],.028)
    # Protect unpigmented cartilage from darkening as head turns. Reduce the
    # green marbling in middle values; keep pores and a warmer capillary tint.
    c=read(p,H.COLOUR)
    roll=sat(.46*side+.27*ridge+.36*pouch+.23*wing+.074*broad+.21*coat)
    # Local skin exchange rather than a flat coat: preserve all high-frequency fields.
    if p.n==414*487:
        def blur(Y):return titan._knit_grid(Y.reshape(414,487),np.ones((414,487)),4,4).ravel()
        avg=np.stack([blur(c[:,i]) for i in range(3)],axis=1)
        c+=mul(avg-c,.813*face*gate_eye*(1.-sat(nostril)))
    c=mul(c,1.+face*(.29*peak+.11*bridge+.172*tip+.12*sept+.123*wing-.29*line+.103*side
       -.417*crease-.19*crease2-.17*browline-.119*keel+.11*ridge-.088*valley
       +.056*upper_pad+.077*coat-.164*g(y-lower-34.,10.92)*middle+.18*L-.17*edges-.225*top-.098*coat+.147*v_line*(coat+.45*top)+.103*jaw+.019*v+.027*a+.012*w))
    c=mix(c,(.033,.041,.021),sat(.46*face*nostril))
    c=mix(c,(.094,.071,.044),sat(.137*face*roll))
    c=mix(c,(.019,.027,.016),.793*root*face)
    saline=read(p,'Titan / saline edge')
    if saline is not None:write(p,'Titan / saline edge',saline*(1.-.32*coat-.279*upper_pad)+face*(.28*side+.38*pouch+.24*peak+.11*pad2+.169*wingbone))
    reduce=read(p,'Titan / nasal recess')
    if reduce is not None:write(p,'Titan / nasal recess',reduce*.63)
    oil=read(p,H.SHEEN)
    relief=read(p,H.RELIEF)
    c=c*np.array([1.011,1.,.994],'f')
    titan._surface(p,c,oil+face*(.178*pouch+.171*peak+.067*wing+.12*ridge+.219*side+.057*w+.042*coat-.018*upper_pad),
                   relief+face*(.074*side+.097*upper_pad+.168*coat+.062*peak+.055*brow))
    return delta
def micro(m):
    if not m or not m.use_nodes:return
    tree=m.node_tree
    bs=next((n for n in tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return
    port=bs.inputs['Normal']
    z=tree.nodes.new('ShaderNodeTexCoord');z.location=(-1229,-2044)
    n=tree.nodes.new('ShaderNodeTexNoise');n.label='Close • sweat grain';n.location=(-1024,-2058)
    n.inputs['Scale'].default_value=214.;n.inputs['Detail'].default_value=2.16;n.inputs['Roughness'].default_value=.519
    tree.links.new(z.outputs['Generated'],n.inputs['Vector'])
    v=tree.nodes.new('ShaderNodeBump');v.label='Stratum • micro-roughness';v.location=(-752,-2028)
    v.inputs['Strength'].default_value=.681;v.inputs['Distance'].default_value=.00158
    tree.links.new(n.outputs[0],v.inputs['Height'])
    if port.is_linked:tree.links.new(port.links[0].from_socket,v.inputs['Normal'])
    tree.links.new(v.outputs['Normal'],port)
    tree.links.new(v.outputs['Normal'],bs.inputs['Coat Normal'])
def physical_lamps(s,t,ret):
    flag='12  /  Last light'
    col=bpy.data.collections.new(flag);s.collection.children.link(col)
    for n,a,b,h in blocks({'take':t,'start':s['First frame'],'end':s['Last frame']}):
        if n not in (14,35,66,68):continue
        s.frame_set(h);bpy.context.view_layer.update()
        def add(*args,**kwargs):return card(s,col,n,*args,**kwargs)
        if n in (66,68):
            a=.082 if n==68 else .0
            add('Salt on the lower lid',(.254,.079+a,-3.134),(.072,.028+a,-3.266),.042,.0074,(1.,.927,.791),51,.46)
            add('Dust through the broken window',(.483,.12+a,-3.624),(.151,-.024+a,-3.431),.104,.124,(.689,.853,1.),59,2.68)
            add('Quartz • cut lip',(.248,-.105+a,-3.031),(.021,-.061+a,-3.23),.162,.017 if n==66 else .012,(.784,.958,1),51,.319)
            add('Backlight • jaw muscle',(.447,-.021+a,-3.362),(.117,-.071+a,-3.259),.117,.048,(.77,.86,1),61,2.3)
            if n==68:add('Occluded sun',(-.348,.381,-3.79),(-.188,.179,-3.421),.159,.136,(.537,.686,.821),56,.68)
        if n==14:
            add('Fire door • graze',(.868,.074,-1.277),(.353,-.021,-1.39),.146,.683,(1.,.927,.754),49,1.75)
            add('Vent • right temple',(.687,.349,-1.539),(.329,.015,-1.29),.144,.365,(.748,.939,1.),55,.59)
            add('Transom • edge of lower jaw',(.584,-.153,-1.601),(.193,-.104,-1.316),.119,.082,(1.,.893,.703),47,2.06)
            add('Vent • silk',(-.594,.517,-1.718),(-.24,.112,-1.823),.097,1.29,(.754,.879,1),64,.414)
        if n==35:
            add('Sun on shoulder',(-.691,.14,-1.358),(-.219,-.031,-1.35),.138,.356,(1.,.926,.782),54,.62)
            add('Eye trace',(-.37,.111,-.845),(.039,.052,-1.171),.06,.043,(.704,.805,1.),40,.73)
        if n in (66,68):
            # A thin, frontal strip bounce, like a black-flagged beam through
            # the shattered window, confined to dentine and the aqueous rim.
            cam=s.camera.matrix_world.normalized().inverted()
            for bank,labels,colr,watt in [('Molar',('upper','lower'),(.855,.949,1.),.056 if n==68 else .014),('Meniscus',('tear','white','pupil','iris'),(.721,.885,1.),.0051 if n==68 else .0033)]:
                recv=bpy.data.collections.new('Window / '+bank)
                loc=Vector((0.,0.,0.))
                graph=bpy.context.evaluated_depsgraph_get()
                for o in H._objects(s):
                    who=titan._identity(o)
                    if who not in [('bust',lab) for lab in labels]:continue
                    recv.objects.link(o)
                    ev=o.evaluated_get(graph)
                    loc+=cam@(ev.matrix_world@(sum((Vector(v) for v in ev.bound_box),Vector())/8))
                if not len(recv.objects):
                    bpy.data.collections.remove(recv)
                    continue
                loc/=len(recv.objects)
                near=loc+Vector((.044,-.055,.182) if bank=='Molar' else (.09,.011,.171))
                b=add('The opening / '+bank,near,loc,.108,watt,colr,63,.19,.477)
                b.light_linking.receiver_collection=recv
                if n==68 and bank=='Molar':
                    for f,power in ((3269,.14),(3276,.117),(3284,.014),(3296,.006),(3311,.009),(3321,.011),(3334,.006),(3347,.007)):
                        s.frame_set(f);bpy.context.view_layer.update()
                        frame=s.camera.matrix_world.normalized().copy();inv=frame.inverted()
                        local=Vector((0.,0.,0.))
                        for tooth in recv.objects:
                            target=tooth.evaluated_get(bpy.context.evaluated_depsgraph_get())
                            pt=target.matrix_world@(sum((Vector(v) for v in target.bound_box),Vector())/8)
                            local+=inv@pt
                        local/=len(recv.objects)
                        offset=Vector((.024,-.004,.193))
                        b.location=frame@(local+offset)
                        b.rotation_euler=(frame.to_3x3()@-offset).to_track_quat('-Z','Y').to_euler()
                        b.keyframe_insert(data_path='location',frame=f)
                        b.keyframe_insert(data_path='rotation_euler',frame=f)
                        b.data.energy=power
                        b.data.keyframe_insert(data_path='energy',frame=f)
                    s.frame_set(h);bpy.context.view_layer.update()
                ret[bank]={'watts':watt,'receivers':len(recv.objects),'target':list(loc)}
    ret['cards']=len(col.objects)
    for o in s.objects:
        if o.type!='LIGHT':continue
        if t in ('Snarl','Resolve'):
            for key,factor in [('Iris card',.322),('Orbital thread',.751),('Top • bone',.82),('Soft return from shoulder',.534),('H2 • brow rake',1.41),('Skyline kick',1.16),('Opposed far return',.857),('Dentine',1.295),('Dental wash',1.63),('Shoulder cyan',1.66),('Wet edge',1.479)]:
                if key in o.name:scale(o.data,'energy',factor);break
    if t=='Corridor':
        for m in bpy.data.materials:
            if not m.use_nodes or not any(k in m.name.casefold() for k in ('silk','stretched','webbing','web •','milk glass','thread')):continue
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED':
                    v=n.inputs['Emission Strength']
                    if not v.is_linked:
                        n.inputs['Emission Color'].default_value=(.573,.781,.866,1)
                        v.default_value=max(.285,v.default_value*2.12)
                    n.inputs['Roughness'].default_value=.198
    if t=='Lattice':
        for o in s.objects:
            if o.type=='LIGHT' and 'Window bounced' in o.name:scale(o.data,'energy',.927)
def apply(s,ctx):
    t=ctx['take'];tag='Mercy / revision 8.2'
    if t not in ('Snarl','Resolve','Lattice','Corridor') or s.get(tag):return {}
    ret=dict(keys=Counter(),keyframes=0,fixed=[],errors=[])
    if t in ('Snarl','Resolve'):
        data=set()
        for o in list(H._objects(s)):
            who=titan._identity(o)
            if not who or who[0]!='bust' or o.data.as_pointer() in data:continue
            label=who[1];data.add(o.data.as_pointer())
            p=SimpleNamespace(o=o,v=H._basis(o.data),n=len(o.data.vertices),audit=ret,now=s.frame_current,take=t,label=label,family='bust')
            if label=='portrait':
                shift=portrait(p);micro(o.data.materials[0])
                ret['sculpted']=p.n
                from mathutils.kdtree import KDTree
                X,Y,Z=_anatomical(p)
                I=np.flatnonzero((Z>51.)&(Y>13.)&(Y<509.))
                kd=KDTree(len(I))
                for i in I:kd.insert(p.v[i].tolist(),int(i))
                kd.balance()
                for hobj in H._objects(s):
                    who=titan._identity(hobj)
                    if who not in [('bust','brow'),('bust','beard'),('bust','tear'),('bust','lashes')]:continue
                    hn=who[1]
                    vv=H._basis(hobj.data)
                    chunk={'brow':3,'beard':9,'tear':1,'lashes':1}[hn]
                    if len(vv)%chunk:continue
                    hp=SimpleNamespace(o=hobj,n=len(vv),v=vv,audit=ret,now=p.now,take=t,label=hn,family='bust')
                    loc=vv.reshape(-1,chunk,3)[:,:3].mean(axis=1)
                    deform=np.zeros_like(loc)
                    for j,r in enumerate(loc):
                        _,i,d=kd.find(r.tolist())
                        if d<.067:deform[j]=shift[i]*min(1.,2.-d/.0335)
                    if hn=='brow':deform[:,1]-=.0089
                    titan._key(hp,'87  Retain follicles • '+hn,np.repeat(deform,chunk,axis=0),limit=.118)
            elif label in ('white','iris','pupil'):
                if read(p,H.COLOUR) is not None:
                    c=read(p,H.COLOUR)
                    write(p,H.COLOUR,c*(.614 if label=='iris' else .578 if label=='white' else 1.))
            elif label in ('upper','lower'):
                u=p.v;med=np.mean(u,axis=0);L=label=='lower'
                side=(u[:,0]-med[0])/(np.ptp(u[:,0])+1.e-6)
                tip=(u[:,2]-u[:,2].min())/max(1.e-5,np.ptp(u[:,2]))
                gate_tip=(tip if L else 1.-tip)**2
                kind=.34+math.sin(med[0]*73)
                v=np.zeros_like(u)
                v[:,2]=(1 if L else -1)*(.0022+.0028*np.cos(91.*med[0])+.0049*side*kind-.0016*np.sin(9.1*side))*gate_tip
                v[:,0]=-.00154*side*gate_tip**1.42
                v[:,2]+=((.0062 if L else -.0008) if t=='Resolve' else (.0036 if L else .0085))*(.3+.7*gate_tip)
                v[:,2]+=(1 if not L else -1)*.0047*np.minimum(1.,(side*2.2)**4)*gate_tip
                v[:,1]=-.005*gate_tip if L else .00036*gate_tip
                titan._key(p,'86  enamel • irregular wear',v,limit=.021)
                if t=='Resolve':
                    v[:,1]=(-.0124 if L else -.0132)*gate_tip
                    v[:,2]=(.021 if L else -.0044)*(.45+.55*gate_tip)
                    titan._key(p,'89  lower incisors • regain the bite',v,[(3269,1.),(3276,.84),(3284,.36),(3298,.29),(3306,.13),(3310,0.),(3333,.21),(3347,.17)],.027)
                if read(p,H.COLOUR) is not None:write(p,H.COLOUR,read(p,H.COLOUR)*[1.258,1.239,1.157])
            elif label in ('pectoral','filament','neck'):
                x,y,z=_anatomical(p)
                shoulder=gate(abs(x-463.),132.,290.)
                over=g(y-213.,293.)
                load=gate(x,586.,689.)*g(x-758.,296.)*over
                titan._key(p,'88  Shoulder / shrug',_volume(-6.52*load,(-9.1 if t=='Snarl' else -13.26)*load,10.31*load),limit=.101)
                pigment=read(p,H.COLOUR)
                if label!='filament' and pigment is not None:
                    c=mix(pigment,(.042,.06,.033),.231*shoulder)
                    write(p,H.COLOUR,c*np.array([.943,1.08,.909],'f'))
        assert ret.get('sculpted',0)>190000,ret
    physical_lamps(s,t,ret)
    s[tag]=True;s.frame_set(ctx['start']);bpy.context.view_layer.update()
    return ret
