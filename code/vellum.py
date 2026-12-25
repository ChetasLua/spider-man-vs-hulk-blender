"""VEL LUM    •    The glance; S40
Last physical pass on the ten-part macro costume after Scarlet and the lamp solve.
No plates, image textures, projectors, handlers or file references. All changes
are native controls, editable 3-D garment surfaces and fitted material nodes.
"""
import bpy, math
import numpy as np
import anatomy_spider as S
from keyring import scale,card
from tailor import basis,layer,role,feed,split

TAG='Vellum  /  camera negative'
REV='5.0'
RIBBON='Vellum  /  piping and bent edge'
DIE='Vellum  /  rolled interference'
E=S.ease
G=S.gaussian


def reflow(scene,ret):
    """Restore local convexity where one fitted temporal patch folds inwards.
    All distances below are metres in a tangent frame on the 3-D head.
    Sample the support envelope of the cowl only, never a film/image contour.
    Apply the same smooth field to cloth, trim and visor to avoid separation.
    """
    actor=[o for o in scene.objects if o.type=='MESH' and any(
        c.name[:2] in {'02','03','04'} for c in o.users_collection)]
    shell=next(o for o in actor if 'fitted shell' in o.name)
    base={o:basis(o) for o in actor}
    h=np.arange(-.024,.125,.001,dtype='f')
    scale=np.arange(-5,6,dtype='f')
    filt=np.exp(-.5*(scale/2.1)**2);filt/=filt.sum()
    def smooth(a):return np.convolve(np.pad(a,5,mode='edge'),filt,mode='valid')
    def cloud(o,f):
        keys=o.data.shape_keys
        point=base[o]
        if keys:
            fit=keys.key_blocks.get('Fit  /  %d'%f)
            if fit:point=S.points(fit.data)
        return point
    def support(q):
        # Right temple support using convex dual parabolic windows. A cap of
        # 6.2 mm prevents a small edge flaw changing the whole cranial mass.
        x,y=q[:,0],q[:,1];idx=(x>.015)&(y>-.031)
        x=x[idx];y=y[idx]
        prof=smooth(np.asarray([np.max(x-141.*(y-a)**2) for a in h]))
        hull=prof.copy()
        for l,r in ((8,8),(12,14),(17,12),(20,17),(14,19),(24,20),(22,24)):
            v=(prof[:-l-r]*r+prof[l+r:]*l)/(l+r)+l*r*.0000034
            hull[l:-r]=np.maximum(hull[l:-r],v)
        shift=smooth(np.clip((hull-prof-.000157)*1.107,0.,.0058))
        if shift.max()>.0027:shift=np.minimum(.0062,shift*1.62)
        else:shift*=.75
        shift*=E(h,.015,.033)*E(h,.113,.091)
        return prof,shift
    work={}
    # Evaluate the actual head rotations in the existing gimbal. Use the
    # front-right tangent of the crown, slightly turned toward the temple.
    for f in range(1959,1985):
        scene.frame_set(f);bpy.context.view_layer.update()
        local=scene.camera.matrix_world.inverted()@shell.matrix_world
        M=np.asarray(local.to_3x3(),dtype='f')
        meridian=np.array([[1.,0.,.108],[0.,1.,.102],[0.,0.,1.]],dtype='f')@M
        u,v=support(cloud(shell,f)@meridian.T)
        work[f]=(meridian,u,v)
    def cushion(o,f):
        M,u,v=work[f]
        if float(v.max())<.00031:return np.zeros_like(base[o])
        x,y,_=(cloud(o,f)@M.T).T
        dist=x-np.interp(y,h,u)
        w=np.interp(y,h,v)*G(dist,.0318)*E(x,.021,.049)
        return w[:,None]*M[0][None,:]
    ret['temple support mm']={}
    for f,(M,u,v) in work.items():
        if float(v.max())<.00031:continue
        peak=0.
        for o in actor:
            d=cushion(o,f)
            if f==1964:
                # An isolated registration tuck occurs only at the top of
                # this beat. Replace it by the adjacent performed surfaces
                # in actor space, including their support, not by warping
                # the piping across the dent. The skeleton, head inclination
                # and closure of the iris still take their original keys.
                live=cloud(o,f)
                prev=cloud(o,f-1)+cushion(o,f-1)
                after=cloud(o,f+1)+cushion(o,f+1)
                mid=(prev+after)*.5
                x,y,_=(mid@M.T).T
                taper=E(x,.012,.046)*E(y,.022,.053)
                d=(mid-live)*taper[:,None]
            amp=float(np.max(np.linalg.norm(d,axis=1)))
            if amp<.000024:continue
            peak=max(peak,amp)
            layer(o,base[o],d,'S40  /  Temple support %d'%f,ret,(1959,1984),
                  [(f-1,0.),(f,1.),(f+1,0.)],limit=.026 if f==1964 else .008)
        ret['temple support mm'][f]=round(peak*1000.,3)
    scene.frame_set(1969);bpy.context.view_layer.update()


def carriage(s,ret):
    # The paired actor and camera gimbals already carry the measured pan and
    # tilt. Remove the incidental DI shift and the compensatory stage offset.
    d=s.camera.data
    root=s.objects.get('CTRL  /  stage')
    assert root and root.parent==s.camera.parent and d.sensor_fit=='HORIZONTAL'
    ret['offset removed']=[round(v,5) for v in root.delta_location]
    root.delta_location=(0.,0.,0.)
    for name in ('shift_x','shift_y'):
        scale(d,name,0.,0.)
    # Keep the focal pull in metres on the optical element and near cheek.
    # Set the aperture between the R2 and R3 extremes to resolve the weave.
    scale(d,'dof.aperture_fstop',0.,6.135)
    scale(d,'dof.focus_distance',1.,-.0059)
    # Exposure ramp for the whip into the close-up and the fast downward nod.
    # Retain the short shutter when the mask stops to hold the gaze.
    for f,speed in [(1959,.635),(1960,.59),(1961,.507),(1962,.42),(1963,.39),(1965,.313),(1976,.321),
                    (1978,.38),(1979,.402),(1980,.441),(1981,.461),(1982,.573),
                    (1983,.645),(1984,.531)]:
        s.render.motion_blur_shutter=speed
        s.keyframe_insert(data_path='render.motion_blur_shutter',frame=f,group='R3 / Lens')
    ret['sensor mm']=[float(d.sensor_width),float(d.lens)]
    ret['recovery']=[]
    for f in (1959,1964,1969,1976,1982,1984):
        s.frame_set(f);bpy.context.view_layer.update()
        assert max(abs(d.shift_x),abs(d.shift_y))<.00002
        z=s.camera.matrix_world.inverted()@s.objects['Cowl origin'].matrix_world.translation
        ret['recovery'].append([f,round(-z.z,6),round(d.dof.focus_distance,6)])
    s.frame_set(1969);bpy.context.view_layer.update()


def seam(o,p,head,ret):
    # A swept capsule, twelve control points per cross-section. Keep the
    # structural centre line, vary edge thickness and roll in material space.
    a=np.zeros_like(p)
    if len(p)%12:
        S.attrib(o.data,RIBBON,a);return np.zeros_like(a)
    q=p.reshape(-1,12,3)
    centre=(q[:,[2,3,4,8,9,10],:]).mean(axis=1)
    x,y,z=centre.T
    along=372.*x+518.*y-281.*z
    direction=q[:,3]-q[:,9]
    direction/=np.maximum(1.e-6,np.linalg.norm(direction,axis=1))[:,None]
    height=q[:,0]-q[:,6]
    height/=np.maximum(1.e-6,np.linalg.norm(height,axis=1))[:,None]
    r=q-centre[:,None,:]
    chord=np.sum(r*direction[:,None,:],axis=2)
    normal=np.sum(r*height[:,None,:],axis=2)
    delta=(-.031 if head else -.234)+.032*np.cos(along*.46)+.022*np.cos(along*1.03)
    arch=(.086+.054*np.sin(.76*along)-.037*np.cos(1.801*along))
    hand=.000037*np.sin(.391*along)+.000017*np.cos(1.73*along)
    d=(direction[:,None,:]*(delta[:,None]*chord+hand[:,None])[...,None]+
       height[:,None,:]*(normal*arch[:,None])[...,None])
    # Black wet-look pewter catches only on the turned edges, not the centre.
    a=a.reshape(-1,12,3)
    a[:,:,0]=np.array([.42,.76,.992,.677,.11,.02,0.,.02,.178,.729,.95,.662])[None,:]
    a[:,:,1]=.5+.5*np.sin(.43*along)[:,None]
    a[:,:,2]=float(head)
    S.attrib(o.data,RIBBON,a.reshape(-1,3))
    ret['welt rings']+=int(len(q))
    return d.reshape(-1,3)


def stack(o,p,ret):
    # The 35 stepped courses, including four nested shutters, have their own
    # bright chamfers. Retain the iris animation; keep the fold below 0.7 mm.
    if len(p)!=3500:return np.zeros_like(p)
    q=p.reshape(35,100,3)
    a=np.zeros_like(q)
    a[:,:,0]=np.array([.01,.21,.88,.81,.51,.16,.11,.36,.09,.01,.02,.77,.71,.15,.10,.32,.03,.01,
                       .05,.68,.59,.15,.14,.39,.11,.04,.02,.67,.43,.17,.23,.45,.13,.03,.0])[:,None]
    a[:,:,1]=np.linspace(0.,1.,35)[:,None]
    a[:,:,2]=np.arange(100,dtype='f')[None,:]
    S.attrib(o.data,RIBBON,a.reshape(-1,3))
    ret['vanes']+=4
    # Make the nested upper plates fold forward at staggered distances
    # from the forehead. The turned edge and its runout stay on the same
    # manifold as the telescoping gaskets; no separate intersection-prone
    # or un-rigged meshes. Tip and the inner iris seat are left unchanged.
    front=q[2]-q[0]
    front/=np.maximum(1.e-7,np.linalg.norm(front,axis=1))[:,None]
    t=a[:,:,2];rho=a[:,:,1]
    hinge=42.14+3.4*rho
    top=E(t,3.,24.)*E(t,hinge+1.1,hinge-.65)
    # One ramp per physical flange, shifted slightly out on the front plane
    # so the eye has a smooth flat lip instead of four round rubber tubes.
    curve=np.array([.0,.0,.06,.07,.09,.017,-.165,-.211,-.14,.101,.167,
                    .09,.048,-.021,-.151,-.184,.12,.198,.222,.108,.082,
                    -.014,-.087,-.141,.116,.169,.212,.164,.109,-.063,-.114,
                    -.063,.0,.0,.0],dtype='f')[:,None]
    land=E(rho,.032,.187)*E(rho,.97,.864)
    fold=top*curve+land*(.391*top-.38*G(t-hinge-.64,1.02))
    return (front[None,:,:]*(.001*fold[:,:,None])).reshape(-1,3)



def lens(o,p,ret):
    # Fixed manufacturing coordinates based on the rest eye. Use vertical
    # louvres skewed to the local tangent on each shoulder of the convex dome.
    side=1. if p[:,0].mean()>0. else -1.
    a=np.zeros_like(p)
    a[:,0]=(.793*p[:,0]+.608*side*p[:,1]+(.274 if side>0 else .018)*p[:,2])/.00095
    a[:,1]=(p[:,2]+.073*side*p[:,0])/.00084
    if len(p)==2376:
        a[:1800,2]=np.repeat(np.r_[1.034,1.015,.988,np.linspace(.947,.055,14),.024],100)
        a[1800:,2]=0.
    S.attrib(o.data,DIE,a)
    ret['diffusers']+=1


def form(o,p):
    # Return the brow and both eye corners to the established glance. This is
    # one continuous field over the shell, its piping and both optical stacks.
    x,y,z=p.T
    d=np.zeros_like(p)
    sx=abs(x)
    front=E(y,-.014,-.065)
    jaw=front*G(z+.068,.036)*G(sx-.031,.047)
    under=G(z+.083,.024)*E(y,.015,-.048)
    cheek=G(z+.022,.026)*G(sx-.055,.022)
    drop=E(z,-.022,-.056)
    angle=G(z-.031,.047)*E(sx,.036,.071)
    crease=G(sx-.051-.23*(z+.052),.0031)*G(z+.055,.024)
    d[:,0]=np.sign(x)*(.00063*jaw+.00029*cheek-.00023*angle)*E(sx,.0,.017)
    d[:,1]=-.00061*under+.00026*front*crease+.00004*np.cos(x*162.)*drop
    d[:,2]=-.00031*under+.00015*cheek
    # A shallow cross-pull at the corners of the mandible.
    wave=(np.sin(754.*z+342.*sx+.233)+.53*np.sin(1195.*z+339.*sx))*jaw*E(sx,.014,.045)
    d[:,1]+=.000073*wave
    return d


def establish(o,kinds,ret):
    p=basis(o);span=(1959,1984)
    head=not any('cervical' in S.label(c.name) for c in o.users_collection)
    keys=o.data.shape_keys
    if keys:
        for key in keys.key_blocks:
            if 'Matched optical shell' in key.name:key.value=.24
            if 'Cervical sweep' in key.name:key.value=.128
    d=form(o,p) if head else np.zeros_like(p)
    if 'piping' in kinds:
        d+=seam(o,p,head,ret)
    elif 'rail' in kinds:
        d+=stack(o,p,ret)
    elif 'study_lens' in kinds:
        lens(o,p,ret)
    if head or 'piping' in kinds:
        layer(o,p,d,'S40  /  Inner jaw and rolled seams',ret,span,limit=.0034)
    if 'study' in kinds:
        # No hand-authored RGB. Only yarn tension, bend and panel overlap;
        # the light position remains independent of the garment.
        u,v,w=p.T
        a=np.zeros_like(p)
        a[:,0]=G(w+.063,.034)*E(v,-.012,-.057)*G(u,.053)
        a[:,1]=G(w-.011,.044)*G(abs(u)-.046,.019)*E(v,-.019,-.05)
        a[:,2]=G(w-.091,.05)*E(v,.023,-.048)
        S.attrib(o.data,RIBBON,a)
    if 'study_body' in kinds:
        x,y,z=p.T
        a=np.zeros_like(p)
        a[:,0]=G(x,.082)*G(z+.094,.117)
        a[:,1]=E(abs(x),.05,.122)*G(z+.128,.053)
        a[:,2]=G(z+.121,.032)
        S.attrib(o.data,RIBBON,a)
    ret['parts']+=1
    ret['vertices']+=len(p)
    o.data.update()

def yarn(b,bs,body):
    bind=b.attr(S.BIND)
    pressure,selvage,outer=split(b,RIBBON,'Cowl   /   jaw, hinge, crown')
    flank=b.noise(bind,34.7,3.42,'Felt   /   change of nap')
    fibre=b.noise(bind,943.,1.57,'Felt   /   brushed tips')
    steep=b.node('LayerWeight','Bias   /   combed silhouette')
    b.put(steep,'Blend',.413)
    incidence=steep.outputs['Facing']
    facing=b.smooth(incidence,.217,.906,.0,1.,'Grazing fibre return')
    base=feed(bs,'Base Color')
    # Slight blackcurrant on front-facing yarn, a chalk red at glancing angle.
    scarlet=(1.171,.81,.931,1.) if not body else (1.194,.738,.761,1.)
    tint=b.mix(facing,scarlet,(1.108,.946,.968,1.),'Bias / plum shadow, vermilion edge')
    base=b.mix(1.,base,tint,'Under-dyed backing','MULTIPLY')
    fold=b.add(b.mul(pressure,.66 if body else .116),b.mul(selvage,.047 if body else .21))
    occlusion=b.sub(1.,b.mul(fold,b.sub(1.,b.mul(.5,facing))))
    base=b.mix(1.,base,occlusion,'Tension   /   material under seam','MULTIPLY')
    # A little lint running in the course of the garment and registered to
    # the original Pattern chart, visible only at the lip of the silhouette.
    uv=b.uv('Pattern')
    xy=b.node('SeparateXYZ','Welt   /   bias axes')
    b.put(xy,0,uv);u,v=xy.outputs[0],xy.outputs[1]
    along=b.add(b.mul(126.*6.283 if not body else 176.*6.283,u),b.mul(.871,flank))
    across=b.add(b.mul(37.*6.283 if not body else 53.*6.283,v),b.mul(.671,fibre))
    pitch=b.scalar('COSINE',b.add(along,b.mul(.97,across)),title='Bias   /   main yarn')
    arch=b.scalar('COSINE',b.sub(along,b.mul(1.46,across)),title='Bias   /   opposing return')
    rib=b.smooth(b.add(pitch,b.mul(.41,arch)),.41,1.14,.0,1.,'Thread   /   recessed crossing')
    base=b.mix(1.,base,b.add(.932,b.mul(.118,rib)),'Welt   /   ironed crossing','MULTIPLY')
    b.put(bs,'Base Color',base)
    nap=b.add(b.mul(.22,flank),b.add(b.mul(.32,rib),b.mul(.46,fibre)))
    rake=b.smooth(nap,.188,.754,.51,1.24,'Pile tilt')
    b.put(bs,'Sheen Weight',b.mul(b.add(.025,b.mul(.079,facing)),rake))
    b.put(bs,'Sheen Tint',(.663,.707,.761,1.))
    b.put(bs,'Sheen Roughness',.637)
    b.put(bs,'Roughness',b.add(.151,b.mul(.819,feed(bs,'Roughness'))))
    b.put(bs,'Specular IOR Level',b.mul(.78,feed(bs,'Specular IOR Level')))
    if bs.inputs.get('Diffuse Roughness'):b.put(bs,'Diffuse Roughness',.347)


def welt(b,bs):
    edge,cross,is_head=split(b,RIBBON,'Piping   /   turn and slant')
    no=b.noise(b.attr(S.BIND),712.,2.74,'Pressed alloy   /   casting variation')
    rolled=b.smooth(edge,.09,.826,.19,1.,'Roll   /   bright chamfer')
    rub=b.mul(rolled,b.add(.742,b.mul(.439,no)))
    tint=b.mix(cross,(.0049,.0088,.0128,1.),(.0087,.0141,.0216,1.),'Pewter   /   blue steel')
    tint=b.mix(rub,tint,(.012,.021,.032,1.),'Welt   /   brushed rim')
    b.put(bs,'Base Color',tint)
    b.put(bs,'Roughness',b.sub(b.add(.526,b.mul(.089,no)),b.mul(.166,rub)))
    b.put(bs,'Metallic',b.add(.164,b.mul(.165,rolled)))
    b.put(bs,'Specular IOR Level',b.add(.09,b.mul(.157,rub)))
    b.put(bs,'Coat Weight',.017);b.put(bs,'Coat Roughness',.347)


def shutter(b,bs,inner):
    edge,radius,cross=split(b,RIBBON,'Shutter   /   six jaw edge channels')
    cast=b.noise(b.attr(S.BIND),617.,2.08,'Aperture   /   satin structure')
    beveled=b.smooth(edge,.01,.727,.0,1.,'Bevel   /   turned rim')
    extension=b.mul(beveled,b.add(.661,b.mul(.526,cast)))
    if inner:
        b.put(bs,'Base Color',(.0017,.0029,.0056,1.))
        b.put(bs,'Specular IOR Level',.078);b.put(bs,'Roughness',.699)
        b.put(bs,'Metallic',.03)
    else:
        medium=b.mix(radius,(.0039,.0088,.014,1.),(.0028,.0051,.0082,1.),'Rail   /   oxide')
        b.put(bs,'Base Color',b.mix(extension,medium,(.005,.015,.023,1.),'Sliding pressure edge'))
        b.put(bs,'Metallic',.347)
        b.put(bs,'Specular IOR Level',b.add(.038,b.mul(.126,extension)))
        b.put(bs,'Roughness',b.sub(b.add(.463,b.mul(.081,cast)),b.mul(.147,extension)))
        b.put(bs,'Coat Weight',.008);b.put(bs,'Coat Roughness',.294)
    # Paired optical leaves meet at the upper temple. Each flange overlaps
    # the next with a staggered terminal; bind-space indices keep the cut in
    # phase even while the operator closes the independent iris.
    d=b.sub(cross,b.add(42.14,b.mul(3.4,radius)))
    gate=b.smooth(radius,.003,.096)
    cut=b.mul(gate,b.smooth(b.scalar('ABSOLUTE',d),.057,.619,1.,0.,'Shutter / leaf junction'))
    shine=b.mul(gate,b.smooth(b.scalar('ABSOLUTE',b.sub(d,.537)),.02,.386,.842,0.,'Shutter / folded lip'))
    col=b.mix(cut,feed(bs,'Base Color'),(.0013,.0019,.0021,1.),'Optic / recess at temple')
    b.put(bs,'Base Color',b.mix(shine,col,(.032,.057,.081,1.),'Optic / blade edge'))
    # An upper blade seated edge-on inside the brow picks up a cool blue
    # highlight from the exterior. Recesses below the pivot stay blued black.
    z=b.node('SeparateXYZ','Lid   /   upper arc');b.put(z,0,b.attr(S.BIND))
    brow=b.smooth(z.outputs[2],.001,.043,.0,1.,'Lid   /   blade crown')
    lip=b.mix(brow,(.676,.854,.96,1.),(.937,1.19,1.26,1.),'Lid   /   bluing')
    b.put(bs,'Base Color',b.mix(1.,feed(bs,'Base Color'),lip,'Lid   /   deep oxide','MULTIPLY'))
    b.put(bs,'Specular IOR Level',b.mul(feed(bs,'Specular IOR Level'),b.sub(1.,cut)))
    n=b.node('Bump','Aperture / bevel')
    b.put(n,'Strength',.547);b.put(n,'Distance',.000137)
    b.put(n,'Height',b.sub(shine,cut))
    if bs.inputs['Normal'].is_linked:b.put(n,'Normal',feed(bs,'Normal'))
    b.put(bs,'Normal',n.outputs['Normal'])


def diffuser(b,bs):
    u,v,r=split(b,DIE,'Optics   /   louvre die pitch')
    # A narrow diffuse-metal comb behind curved satin glass. The lighting
    # direction changes with the head, while the weave rotates with the dome.
    a=b.mul(6.283185,b.add(u,b.mul(.09,v)))
    h=b.mul(6.283185,b.sub(v,b.mul(.151,u)))
    rib=b.scalar('COSINE',b.add(a,b.mul(.371,b.scalar('SINE',h))),title='Mesh   /   ribbed louvre')
    lumen=b.scalar('COSINE',b.sub(h,b.mul(.075,a)),title='Mesh   /   light trap')
    occlude=b.add(b.mul(.801,rib),b.mul(.24,lumen))
    punch=b.smooth(occlude,-.535,.691,.297,1.571,'Mesh   /   punched daylight')
    falloff=b.smooth(r,.746,1.021,1.047,.596,'Lens   /   edge occlusion')
    mesh=b.mul(punch,falloff)
    base=feed(bs,'Base Color')
    base=b.mix(1.,base,(1.136,1.048,.999,1.),'Lens   /   unbleached diffuser','MULTIPLY')
    base=b.mix(1.,base,mesh,'Lens   /   physical mesh','MULTIPLY')
    b.put(bs,'Base Color',base)
    b.put(bs,'Emission Color',base)
    b.put(bs,'Emission Strength',.059)
    b.put(bs,'Specular IOR Level',.102);b.put(bs,'Roughness',.403)
    b.put(bs,'Metallic',.106);b.put(bs,'Coat Weight',.024);b.put(bs,'Coat Roughness',.329)
    emboss=b.node('Bump','Lens   /   louvre lips')
    b.put(emboss,'Strength',.089);b.put(emboss,'Distance',.000045)
    b.put(emboss,'Height',punch)
    if bs.inputs['Normal'].is_linked:b.put(emboss,'Normal',feed(bs,'Normal'))
    b.put(bs,'Normal',emboss.outputs['Normal'])


def finish(m,kind):
    tree=m.node_tree
    b=S.Nodes(tree)
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    if kind in {'study','study_body'}:yarn(b,bs,kind=='study_body')
    elif kind=='piping':welt(b,bs)
    elif kind=='study_lens':diffuser(b,bs)
    elif kind in {'rail','groove'}:shutter(b,bs,kind=='groove')
    else:raise ValueError(kind)
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    b.finish(out,1030,738,238)
    m[TAG]=REV

def corona(s,ret):
    # A second, nearer skyline. Separated shafts and illuminated parapets
    # interrupt the line of uniformly blurred distant building tops while
    # retaining the basin and the avenue running down to the park.
    anchor=next((o for o in s.objects if 'City   /   Financial district' in o.name),None)
    if anchor is None:return
    rng=np.random.default_rng(1969)
    vertices=[];faces=[];tones=[]
    def bay(x,y,z,w,d,h,tint):
        i=len(vertices)
        vertices.extend([(x+u*w,y+v*d,z+k*h) for k in (0,1)
            for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))])
        faces.extend(tuple(i+k for k in q) for q in
            ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
        tones.extend([(*tint,1.)]*8)
    limestone=np.array([[.761,.657,.531],[.278,.229,.196],[.635,.624,.58],
                        [.344,.351,.381],[.081,.122,.177],[.343,.291,.263],
                        [.628,.653,.661],[.837,.759,.644],[.227,.235,.264]])
    n=0
    for j,(b,lo,hi) in enumerate(((836.,-.241,.112),(1093.,-.256,.093),(1625.,-.523,.083))):
        for bearing in np.arange(lo,hi,.024 if j!=2 else .019):
            y=b+rng.uniform(-38.,38.)
            x=y*(bearing+rng.uniform(-.005,.005))
            if bearing<-.182 and j<2:continue
            if -.163<bearing<-.147 and j==0:continue
            w=rng.uniform(.008,.021)*b
            d=rng.uniform(.79,1.16)*w
            h=rng.uniform(42.,89.)+51.*rng.random()**3.1
            sun=1.1*np.exp(-((bearing+.155)/.188)**2)
            hue=limestone[rng.integers(len(limestone))]*(.49+.811*sun+.57*rng.random())
            if rng.random()<.156:hue+=np.array([.501,.427,.341])*sun
            z=-237.
            bay(x,y,z,w,d,h,hue)
            bay(x,y,z+h,.889*w,.848*d,w*.115,hue*.831)
            if h>52.:
                add=rng.uniform(.354,1.084)*w
                bay(x,y,z+h+.092*w,.711*w,.674*d,add,hue*1.107)
                bay(x+w*.057,y,z+h+.092*w+add,.45*w,.417*d,w*.226,hue*.688)
            n+=1
    # Lower the pace from towers to median-height walk-ups at the park edge.
    # Dense blocks catch the break in the sky facing the financial district;
    # preserve the view of the water between the taller groups of shafts.
    for row,y0 in enumerate((688.,764.,932.,1086.,1260.)):
        for bearing in np.arange(-.193 if row<3 else -.169,.113,.019):
            y=y0+rng.uniform(-23.,23.)
            x=y*(bearing+rng.uniform(-.003,.003))
            w=rng.uniform(.011,.019)*y
            d=rng.uniform(.79,1.16)*w
            h=rng.uniform(21.,63.)+row*4.5
            hue=limestone[rng.integers(len(limestone))]*(.66+1.17*rng.random())
            bay(x,y,-246.,w,d,h+9.,hue)
            bay(x,y,-237.+h,w*.721,d*.68,rng.uniform(1.6,7.12),hue*.84)
            n+=1
    me=bpy.data.meshes.new('S40 | Limestone   /   setbacks')
    me.from_pydata(vertices,[],faces);me.update()
    channel=me.color_attributes.new(name='Daylight',type='FLOAT_COLOR',domain='POINT')
    channel.data.foreach_set('color',np.asarray(tones,dtype='f').ravel())
    me.materials.append(anchor.data.materials[0])
    o=bpy.data.objects.new('S40 | Near bank   /   parapets',me)
    anchor.users_collection[0].objects.link(o)
    o.display_type='WIRE';o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    o.rotation_euler=anchor.rotation_euler
    o.hide_set(True)
    ret['new rooftops']=n


def autumn(s,ret):
    # Southern sky is still a continuous three-dimensional dome. Thicken the
    # right-hand storm front; open the clouds on the west side of the river.
    m=next((m for m in bpy.data.materials if 'Occluded sun • autumn' in m.name),None)
    if not m:return
    t=m.node_tree;g=t.nodes
    if not (g.get('Thunderbank') and g.get('Cloud bank') and g.get('Spherical bearing')):return
    colors=[(.622,.671,.635),(.624,.681,.649),(.688,.733,.689),(.4,.482,.499),
            (.216,.312,.351),(.146,.223,.265),(.105,.183,.231),(.081,.148,.19),
            (.061,.119,.167),(.037,.072,.113)]
    ramp=g['Thunderbank'].color_ramp
    if len(ramp.elements)==len(colors):
        for el,c in zip(ramp.elements,colors):el.color=(*c,1.)
    if g.get('Storm gradient'):g['Storm gradient'].inputs[1].default_value=.118
    if g.get('Shelf undulation'):
        g['Shelf undulation'].inputs[1].default_value=.18
        g['Shelf undulation'].inputs[2].default_value=-.093
    if g.get('Southwest edge'):g['Southwest edge'].inputs[2].default_value=(.891,.899,.793,1.)
    if g.get('Bright break'):
        g['Bright break'].inputs[2].default_value=.146
        g['Bright break'].inputs[3].default_value=.718
    if g.get('Distant cloud strata'):g['Distant cloud strata'].inputs[1].default_value=(2.44,2.71,13.12)
    if g.get('Distant rain'):
        g['Distant rain'].inputs[1].default_value=.168;g['Distant rain'].inputs[2].default_value=.911
    b=S.Nodes(t)
    normal=g['Spherical bearing'].outputs[0]
    gap=b.node('VectorMath','Rift   /   silver light over the park')
    gap.operation='DISTANCE';b.put(gap,0,normal);b.put(gap,1,(-.378,.835,.409))
    west=b.smooth(gap.outputs['Value'],.044,.428,.716,0.,'Rift   /   half penumbra')
    weather=b.noise(normal,4.76,6.,'Rift   /   glaciated layer')
    fog=b.mul(west,b.smooth(weather,.237,.755,.516,1.135,'Rift   /   wind fringe'))
    emit=g['Cloud bank']
    b.put(emit,0,b.mix(fog,feed(emit,0),(.84,.847,.794,1.),'Break in the clouds'))
    b.finish(next(n for n in g if n.type=='OUTPUT_MATERIAL'),1034,727,239)
    ret['weather']='angular cloud bank, directional fissure'
    district=next((m for m in bpy.data.materials if 'Rain light and mineral sills' in m.name),None)
    if not district:return
    t=district.node_tree;g=t.nodes
    stone=g.get('Daylight on stone')
    if not stone:return
    b=S.Nodes(t)
    geo=b.node('NewGeometry','Rain   /   depth beyond park')
    splitxyz=b.node('SeparateXYZ','River axis');b.put(splitxyz,0,geo.outputs['Position'])
    depth=splitxyz.outputs[1]
    day=feed(stone,'Emission Color')
    warmth=b.smooth(depth,1820.,3680.,.0,1.,'Rain   /   far bank')
    sun=b.mix(warmth,(.777,.804,.849,1.),(1.294,1.131,.971,1.),'Rain   /   warm distance')
    field=b.mix(1.,day,sun,'Daylight through the storm','MULTIPLY')
    veil=b.smooth(depth,3410.,8020.,.0,.3,'Rain   /   smoke line')
    field=b.mix(veil,field,(.224,.334,.381,1.),'Distance haze')
    # Narrow shaft of sunlight touching the far bank; each real volume
    # retains its own glazed faces and its shadow edge.
    rain=b.smooth(depth,2310.,3230.,.0,1.,'Sun   /   lee of the storm')
    edge=b.smooth(depth,3790.,4860.,1.,0.,'Sun   /   river margin')
    band=b.mul(rain,edge)
    tint=b.mix(band,(.942,.967,.991,1.),(1.224,1.131,1.007,1.),'Sun   /   limestone')
    field=b.mix(1.,field,tint,'Sun   /   reflected light','MULTIPLY')
    easting=splitxyz.outputs[0]
    coast=b.smooth(easting,-311.,2070.,.0,.79,'East   /   rain over the river')
    east=b.mix(veil,(.149,.222,.283,1.),(.21,.314,.394,1.),'East   /   lifted depth')
    field=b.mix(coast,field,east,'East   /   blue squall')
    for ob in s.objects:
        if ob.name.startswith('City   /   '):
            ob.location.z-=9.8
            # Take up the horizon in the common city rig without changing
            # the local shoulder/cowl roll. Reservoir and park move together.
            ob.rotation_euler=(.021,-.037,0.)
            if 'sycamores' in ob.name or 'reservoir' in ob.name:ob.location.x-=51.
            if 'Outer islands' in ob.name or 'Horizon' in ob.name:
                ob.location.z-=27.8
    b.put(stone,'Emission Color',field)
    b.put(stone,'Base Color',field)
    b.finish(next(n for n in g if n.type=='OUTPUT_MATERIAL'),1200,760,235)


def banks(s,ret):
    col=bpy.data.collections.new('14   |   Reservoir   •   April light')
    s.collection.children.link(col)
    strengths={'Window • left':.858,'Window • right':1.159,'Direct right':1.11,
               'Overhead':.851,'Blade • behind':1.087,'Tempered left':.722,
               'Frontal return':.794,'Card left':.932,'Diffuser return':.761,
               'Horizon':.669,'Dust glancing over suit':.953}
    for o in s.objects:
        if o.type!='LIGHT':continue
        for k,v in strengths.items():
            if k in o.name:
                scale(o.data,'energy',v);ret['lamps'][o.name]=v
                break
    def box(label,loc,dest,w,p,temperature,angle,h):
        lamp=card(s,col,40,label,loc,dest,w,p,temperature,angle,h)
        lamp.visible_diffuse=False
        return lamp
    box('Silver   /   crown and temple',(-.139,.247,-.589),(-.033,.068,-.612),
        .142,.046,(.699,.856,1.),64,1.13)
    box('Warm sky   /   vane face',(.244,.089,-.539),(.074,-.006,-.579),
        .058,.022,(1.,.961,.883),53,2.81)
    box('Shadow side   /   optic roll',(-.206,.098,-.401),(-.062,-.003,-.554),
        .083,.016,(.636,.807,1.),41,2.04)
    # A narrow amber return from the east bank breaks over the right mask
    # just as it turns to the descending glance. The fittings get one short,
    # directional glint rather than a uniform coat of silver.
    light=card(s,col,40,'East   /   arc through squall',(.29,.151,-.622),
          (.065,.029,-.564),.116,.074,(1.,.932,.827),61,1.86)
    for f,power in [(1959,.311),(1964,.064),(1969,.049),(1976,.082),(1984,.069)]:
        light.data.energy=power;light.data.keyframe_insert('energy',frame=f,group='East bank')
    ret['specular boxes']=len(col.objects)-1


def apply(scene,ctx):
    if ctx['take']!='Mask' or scene.get(TAG):return {}
    ret={'version':REV,'take':'Mask','parts':0,'vertices':0,'vanes':0,'diffusers':0,
         'welt rings':0,'sculpts':{},'materials':{},'lamps':{},'preserve':[],
         'errors':[],'animation_keys':0}
    assert scene.frame_start==1959 and scene.frame_end==1984
    scene.frame_set(1969);bpy.context.view_layer.update()
    carriage(scene,ret)
    mats={}
    for o in list(scene.objects):
        if o.type!='MESH':continue
        parts={m:role(m,'Mask') for m in o.data.materials if m and role(m,'Mask')}
        if not parts:continue
        assert not o.library and not o.data.library
        establish(o,set(parts.values()),ret)
        mats.update(parts)
    assert ret['parts']==10 and ret['vertices']==78802 and ret['vanes']==8 and ret['diffusers']==2,ret
    for m,kind in mats.items():
        finish(m,kind)
        ret['materials'][m.name]=kind
    reflow(scene,ret)
    banks(scene,ret);autumn(scene,ret);corona(scene,ret)
    scene[TAG]=REV
    scene.frame_set(ctx['start']);bpy.context.view_layer.update()
    print('[Vellum]',REV,ret['parts'],'assemblies;',ret['welt rings'],'rings; iris stacks:',ret['vanes'],flush=True)
    return ret
