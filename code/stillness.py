"""Stillness | additional expression shapes, nose, eyelid and jaw.
Real continuous point fields on the two linked stage busts. No plate."""
import bpy, math, numpy as np
from types import SimpleNamespace
from collections import Counter
from mathutils import Vector,Euler,Quaternion
from mathutils.kdtree import KDTree
from express import read,write
from keyring import scale,card
from lab import SHOTS
import anatomy_hulk as H,titan
from anatomy_hulk import _anatomical,_volume,_field,sat,g,gate,ellipse,mix,mul
from pore import _mouth
def profile(p):
    L=p.take=='Snarl'
    x,y,z=_anatomical(p);front=gate(z,91.,160.)
    def E(cx,cy,a,b,t=0.):return ellipse(x,y,cx,cy,a,b,t)
    lo=_field(x,y,z,17.8,971);grain=_field(x,y,z,5.31,918)
    sx,sy,sd=_anatomical(SimpleNamespace(v=titan._sample(p,3143 if L else 3294)))
    # Smooth combined corrections in head space, rather than founding another
    # crease upon a crease. Preserve the lip opening and the blink shape.
    def comb(data,sx,sy):
        return titan._knit_grid(data.reshape(414,487),front.reshape(414,487),sx,sy).ravel()
    nose=E(495.,224.,76.,47.);ridge=E(495.,201.,32.,69.)
    bulb=E(493.,222.,32.,23.,.064);mid=E(492.,242.,24.,15.)
    sept=E(494.,250.,16.,13.)
    bl=E(446.,220.,17.,13.,.21);br=E(535.,225.,19.,13.,-.18)
    # The wings are cut underneath, and curl up either side of the septum.
    def nare(a,b,t,side):
        u=(x-a)*side
        m=y-b-t*u-.011*u*u
        cut=g(m,3.45)*g(u,14.1)
        cuff=g(m+5.22,4.96)*g(u-1.9,14.)
        base=g(m-3.7,5.9)*g(u+1.7,12.)
        return cut,cuff,base
    l,r=nare(452.,235.9,-.221,-1),nare(535.,236.6,-.271,1)
    slot,bound,sill=[a+b for a,b in zip(l,r)]
    wing=E(447.,223.,30.,24.,.16)+E(537.,224.,27.,22.,-.31)
    furrow=E(492.,291.,9.9,31.,-.21)
    ventricle=E(508.,286.,13.,39.,.104)+E(478.,290.,12.,46.,-.076)
    dx=-.123*(x-496.)*nose-9.19*nose-5.64*bulb-2.87*ridge+1.31*grain*wing
    dy=-3.82*nose-1.83*sept-.49*slot-3.66*bulb+1.81*wing
    dz=6.72*bulb+4.31*mid-3.56*sept+2.46*bound-12.21*slot-3.06*sill-1.98*wing
    dz+=8.63*ridge-6.57*furrow+3.6*ventricle-2.21*br+2.06*bl
    fa=sat(.82*(E(489.,208.,69.,49.)+.41*wing))
    dz+=np.clip(comb(sd,6,5)-sd,-15.,15.)*fa
    # Medial brow mass and a low sinuous fold, not the flat triangular cheek.
    frown=E(462.,96.,18.,54.,.17)+E(518.,91.,14.,51.,-.16)
    spot=E(402.,103.,69.,32.,.118)+E(575.,112.,56.,36.,-.13)
    pillar=E(495.,102.,12.3,52.,-.074)
    U=x-H._smooth_curve(y,[159,186,216,242,271,306,353,390],[465,429,404,379,357,332,319,315])
    V=x-H._smooth_curve(y,[152,186,210,235,261,284,321,350,384],[511,535,547,563,582,596,606,612,616])
    extent=g(y-252,97.)*gate(y,158.,187.)
    groove=extent*(g(U+grain*.33,7.7)+g(V+grain*.55,6.6))
    pig=extent*(g(U-13.,14.)+g(V+12.,12.))
    sidewall=extent*(g(U+17.,16.)+g(V-17.,19.))
    flare=E(354.,212.,68.,49.)+E(610.,206.,57.,51.)
    veil=E(337.,255.,71.,72.)+E(613.,264.,62.,76.)
    lip=E(461.,367.,139.,58.)
    dx+=.027*(x-470.)*veil+.041*(x-473.)*flare
    dy+=1.82*spot-2.13*frown-.46*lo*flare
    dz+=6.34*frown+4.43*spot-4.19*pillar+7.51*flare-5.62*groove+4.64*sidewall+2.79*pig
    dz+=np.clip(comb(sd,8,7)-sd,-22.,22.)*sat(.49*veil+.7*extent*gate(abs(x-488.),55.,96.))
    # Separate the catching tarsal rim from its accompanying divot.
    lash=pad=bag=cleft=shadow=0.
    for a,b,w in [(388,143,1.03),(580,161,.94)]:
        u=x-a;v=y-b-.104*u+.0025*u*u;co=g(u,34.)
        lash+=co*g(v+9.,7.)
        pad+=co*g(v-10.,6.72)
        bag+=g(u,44.)*g(v-18.5,11.8)
        cleft+=g(u,50.)*g(v-27.8+lo*.64,4.2)
        shadow+=g(u,43.)*g(v+5.,15.3)
    dx-=2.1*bag
    dy+=1.69*bag+.7*lash-1.21*pad+1.3*cleft
    dz+=1.87*pad+2.36*bag-3.6*cleft-1.08*lash
    # Chin pressure converges the soft corners but not the rigid jaw.
    upper,lower=_mouth(x)
    wet=gate(x,335.,383.)*gate(x,603.,556.)
    U=g(y-upper+6.7,10.8)*wet
    B=g(y-lower-9.4,15.6)*wet
    belly=g(y-lower-16.,10.6)*wet
    fold=g(y-lower-29.,9.8)*wet
    chin=E(463.,445.,93.,48.)
    corners=E(356.,365.,42.,33.,.11)+E(580.,365.,45.,41.,-.18)
    aperture=E(467.,377.,124.,26.)
    centre=E(465.,373.,74.,48.)
    dx+=-.11*(x-467.)*lip-.084*(x-473.)*corners+1.27*B+1.14*grain*B
    dy+=(-7.52 if L else -7.01)*corners+(4.53 if L else 1.24)*lip+1.94*U+3.21*belly+.98*chin
    dz+=-14.6*B-3.91*belly+5.83*fold+3.69*chin-6.81*corners-1.17*U-2.6*aperture
    dz+=np.clip(comb(sd,3,2)-sd,-6.,6.)*sat(B*.69+.2*U)+.433*grain*B
    dx+=.025*(x-462.)*chin-.018*(x-475.)*centre
    # Hair, pores and pigment vary at different frequencies. A thin higher
    # roughness patch runs across the lower lip, except the actual waterline.
    c=read(p,H.COLOUR);oil=read(p,H.SHEEN);r=read(p,H.RELIEF);salt=read(p,'Titan / saline edge')
    scatter=E(443.,331.,149.,68.)+E(458.,440.,148.,72.)
    c=mix(c,(.066,.082,.057),front*sat(.163*veil+.147*ridge+.108*wing))
    c=mix(c,(.032,.041,.038),front*sat(.13*scatter+.37*chin+.25*B))
    c=mul(c,1+front*(.13*ridge+.061*bulb-.11*mid-.48*slot-.16*bound-.16*sept-.23*furrow+.06*ventricle
        -.08*spot-.168*pillar+.056*frown-.24*groove+.101*sidewall-.11*pig+.151*flare
        -.158*cleft+.141*pad+.067*bag-.154*shadow-.171*corners-.159*B-.096*belly+.074*fold
        +.027*grain+.018*lo))
    c=mix(c,(.0027,.0031,.0028),sat(front*(.83*slot+.21*sill+.2*groove)))
    oil=oil*(1.-front*(.41*B+.28*belly+.18*wing+.056*spot))+front*(.112*flare+.101*bag+.11*ridge+.05*bulb)
    r=r*(1.-front*(.11*wing+.19*B+.09*veil+.07*chin))+front*(.052*spot+.048*scatter)
    if salt is not None:write(p,'Titan / saline edge',sat(salt*(1.-front*(.49*B+.1*wing))+.073*front*pad))
    titan._surface(p,np.clip(c,.0004,.39),sat(oil),sat(r))
    # Allow the eyelid track to breathe freely within the socket.
    eye=E(387.,143.,51.,23.,.11)+E(580.,160.,48.,25.,.14)
    mask=1.-sat(eye*1.81)*.987
    dx+=2.81*bulb+1.64*ridge-.061*(x-494.)*wing
    dy+=1.27*bulb+1.94*mid+3.52*sept-1.21*slot
    dz+=-7.97*mid+3.31*bound+2.33*flare-2.12*bulb+.88*sill
    small=E(465.,371.,117.,30.)
    dy+=-1.67*U-.89*lip+(3.81 if L else 6.23)*corners-.95*B
    dz+=-3.51*belly-2.74*B+2.82*lip+1.79*chin-2.17*pig+1.97*flare
    soft=comb(sd+dz,7,7)-sd-dz
    dz+=np.clip(soft,-13.,13.)*sat(.57*veil+.82*groove+.35*pig)
    # Lift the central septum, spread the highlight laterally, leave the
    # nostrils occluded by curved alar tissue rather than a sharp V shape.
    low=E(493,229,51,34)
    bridge=E(496,190,33,50,.04)
    hollow=E(477,243,29,14)
    J=E(491.,235.,13.,30.)
    wings=E(454.,226.,29.,22.)+E(532.,226.,28.,24.)
    dx+=.176*(x-493.)*low-.143*(x-496.)*wings-5.24*J-1.789*bridge
    dy+=-5.37*sept+1.53*wing+1.14*slot+2.4*ridge
    dz+=-11.31*J+3.63*ridge+4.44*wing-3.14*slot+1.18*sept+4.64*mid
    allof=sd+dz
    dz+=np.clip(comb(allof,9,4)-allof,-16.,16.)*sat(.98*low+.26*bridge)
    dx+=.047*(x-466.)*lip-1.76*corners
    dy+=2.66*corners-1.726*U+1.64*B+2.14*belly+.822*fold
    dz+=2.97*belly-1.04*B-4.89*fold-1.57*lip+4.21*corners
    # Deepen the levator channel and make the lower cheek sit forward.
    dx+=.019*(x-478)*veil
    dz+=-4.97*groove+3.15*sidewall+1.1*pig+2.46*flare
    c=mul(c,1.+front*(.086*veil-.33*groove-.082*pig+.22*sidewall-.07*J-.159*mid-.136*sept+.08*wing
        +.024*lip+.13*ridge-.113*U-.183*B+.151*chin-.14*spot-.076*corners+.156*pad))
    c=mix(c,(.097,.128,.087),.084*front*sat(.93*lo+.88*veil+.51*frown))
    titan._surface(p,np.clip(c,.0004,.39),sat(oil*(1.-front*(.31*B+.38*belly+.12*spot+.11*flare))),sat(r*(1.+front*(.183*scatter+.147*lo+.083*flare))))
    return mul(_volume(dx,dy,dz),front*mask)
def apply(s,ctx):
    take=ctx['take']
    if s.get('Stillness') or take not in ('Snarl','Resolve'):return {}
    assert s.get('Solace')
    L=take=='Snarl';n=66 if L else 68
    s.frame_set(SHOTS[n-1]['hero']);bpy.context.view_layer.update()
    ret={'errors':[],'fixed':[],'keys':Counter(),'keyframes':0}
    known={}
    for o in H._objects(s):
        fam,k=titan._identity(o) or (None,None)
        if fam!='bust':continue
        v=H._basis(o.data)
        p=SimpleNamespace(o=o,v=v,n=len(v),take=take,label=k,audit=ret,now=ctx['start'],last=ctx['end'],family=fam)
        known.setdefault(k,[]).append(p)
    p=known['portrait'][0]
    delta=profile(p)
    titan._key(p,'99  Sill, muzzle and levator',delta,limit=.171)
    x,y,z=_anatomical(p);index=np.flatnonzero((z>68.)&(y>18.)&(y<515.))
    kd=KDTree(len(index))
    for i in index:kd.insert(p.v[i],int(i))
    kd.balance()
    for key,group in [('brow',3),('beard',9),('tear',1),('lashes',1)]:
        for h in known[key]:
            assert not h.n%group
            roots=h.v.reshape(-1,group,3)[:,:3].mean(axis=1)
            pts=[]
            for v in roots:
                _,j,d=kd.find(v)
                pts.append(delta[j]*max(0.,min(1.,2.-d/.043)))
            titan._key(h,'99  Follicle • '+key,np.repeat(np.array(pts),group,axis=0),limit=.166)
    def offset(ob,x,y,z):
        q=Euler((x,y,z)).to_quaternion()
        if ob.rotation_mode=='QUATERNION':ob.delta_rotation_quaternion=q@ob.delta_rotation_quaternion
        else:ob.delta_rotation_euler=(q@ob.delta_rotation_euler.to_quaternion()).to_euler(ob.rotation_mode)
    for tag in ('upper','lower'):
        for h in known[tag]:
            up=tag=='upper';k=int(h.o.name.split('|')[-1].strip())
            v=h.v;mid=v.mean(axis=0);zmin=np.min(v[:,2]);hgt=np.ptp(v[:,2]);local=(v[:,2]-zmin)/hgt
            incisal=(1.-local) if up else local
            u=(v[:,0]-mid[0])/np.ptp(v[:,0])
            q=math.sin(4.97*k);l=math.sin(8.78*k)
            amount=.79+.18*math.cos((k-6.)*.36)
            J=np.zeros_like(v)
            J[:,0]=-.066*mid[0]+.00256*l+.0015*u+.0019*q*incisal
            J[:,1]=.0034*l+(.00126 if up else .00762)*incisal
            J[:,2]=(.0242 if up else .0167)*amount+incisal*(.0021*q+.00466*l*u)
            if up:
                J[:,2]+=.0033*q-.0069*math.sin(.803*k+.531)
            titan._key(h,'100  Occlusion • enamel',J,limit=.053)
            attr=read(h,H.COLOUR)
            if attr is not None:
                attr=mul(attr,(.743 if up else 1.069)*(1.+q*.067-.076*l+.122*incisal))
                write(h,H.COLOUR,attr)
    for h in known['pupil']:
        l=h.o.name.endswith('L')
        offset(h.o.parent,-.012 if l else -.007,.0,-.018 if l else -.048)
    for tag in ('white','iris','pupil'):
        for h in known[tag]:
            attr=read(h,H.COLOUR)
            if attr is not None:write(h,H.COLOUR,attr*{'white':1.73,'iris':.421,'pupil':.81}[tag])
    for o in s.objects:
        if 'Window reflection' in o.name:
            o.scale.x*=.543;o.scale.z*=.473
            o.location.x+=.0058
        if o.type=='LIGHT':
            for name,f in [('Wet lip',.346),('Quartz • cut lip',.657),('Belled white',.466),('Salt on the lower lid',1.28),
                ('Corneal return',.66),('Tear meniscus',.771),('Sclera | wet catch',.604),('Cheek turnover',1.718),
                ('Dentine',.742),('opening / Molar',1.16 if L else 1.87),('Eye / alley',1.844),('Frayed cotton',.155),
                ('Shoulder cyan',.314),('Soft return from shoulder',1.235),('Day through dust',1.36),('Stone fill',1.868),
                ('Bay | Through spill',2.18),('Cold return',1.46),('Diffuse morning',.217),('Chin return',.896),
                ('Wing | on bridge',1.34),('Reach • lashes',.893),('Crown | behind brow',1.71),('Rim brush',.41),
                ('Silver   /   Wet edge',.35),('Dust through',1.62),('Crest | shoulder ridge',.318),('Shoulder edge',.632),('Sunlight | low gold',.621)]:
                if name.lower() in o.name.lower():scale(o.data,'energy',f);break
    col=bpy.data.collections.new('22   /   Stillness');s.collection.children.link(col)
    def bounced(name,loc,tip,size,power,hue,spread,ratio,tags):
        if not L:
            loc=tuple(a+b for a,b in zip(loc,(-.024,.016,-.049)))
            tip=tuple(a+b for a,b in zip(tip,(-.024,.016,-.049)))
        o=card(s,col,n,name,loc,tip,size,power,hue,spread,ratio,.639)
        link=bpy.data.collections.new('22     /    '+name)
        for tag in tags:
            for p in known[tag]:link.objects.link(p.o)
        o.light_linking.receiver_collection=link
    bounced('Sky into the fold',(.263,.143,-3.186),(.102,.016,-3.249),.213,.0193,(.724,.92,1.),53,.83,['portrait','tear'])
    bounced('Back of the bridge',(.098,.182,-3.223),(.009,.04,-3.239),.107,.0057,(.637,.864,.918),52,.73,['portrait','brow'])
    bounced('Open up the shadow',(-.25,.069,-3.076),(-.083,.051,-3.278),.187,.00142,(.618,.913,1.),61,1.338,['pinna','portrait','iris','white','tear'])
    bounced('Gum line',(.073,-.161,-3.184),(.02,-.128,-3.287),.037,.0162,(.655,.917,1.),57,.6,['lower'])
    bounced('Back of neck',(.335,.216,-3.696),(.244,.079,-3.493),.191,.097,(.681,.899,.972),78,.48,['pectoral','neck','filament'])
    for m in known['pectoral'][0].o.data.materials:
        if m and m.use_nodes:
            for node in m.node_tree.nodes:
                if node.type=='BUMP':node.inputs['Distance'].default_value*=.691
    traps=known['pectoral'][0].o.parent
    traps.delta_location.z+=-.0149 if L else -.0081
    offset(traps,(.029 if L else .031),-.078 if L else -.021,.101)
    offset(known['portrait'][0].o.parent,.0237 if L else .014,-.012,-.031 if L else -.012)
    scale(s.camera.data,'shift_x',1.,.0027 if L else .0157)
    scale(s.camera.data,'shift_y',1.,.003 if L else .0103)
    scale(s.camera.data,'lens',1.021 if L else 1.012)
    # Secondary fibres that overlie the shoulder should catch narrow glints only.
    for p in known['filament']:
        for m in p.o.data.materials:
            if m and m.use_nodes:
                for node in m.node_tree.nodes:
                    if node.type=='BSDF_PRINCIPLED':
                        for k in ('Emission Strength','Specular IOR Level'):
                            if not node.inputs[k].is_linked:node.inputs[k].default_value*=.63
    s['Stillness']='1.0 • Sill and expression layer'
    s.frame_set(ctx['start']);bpy.context.view_layer.update()
    return ret
