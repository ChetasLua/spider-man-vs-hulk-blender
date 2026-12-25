"""Macro retrieval prop shot. Geometry is modeled at its true centimeter scale."""
from stage import *
HERE=Path(__file__).resolve().parent
fK=[(456,386,245),(457,386,244),(458,386,245),(459,387,244),(460,377,247),(461,368,244),(462,359,243),(463,353,245),(464,349,247),(465,348,250),(466,391,244),(467,480,233),(468,630,208),(469,791,171),(470,951,122),(471,1167,58)]
A=V((9.,.0,.0));Q=R(53.4,.0,.0);fx=1698.;depth=.558
eye=A-Q@V(((386.-480.)*depth/fx,(270.-268.)*depth/fx,-depth))
def ray(u,v,z):
    p=Q@V(((u-480.)/fx,(270.-v)/fx,-1.))
    return eye+p*((z-eye.z)/p.z)
def seat(f):
    u,v=I(fK,f)
    z,p,b,r=I([(456,.00039,.0,.0,-12.),(459,.00039,.0,.0,-11.),(461,.0021,2.,5.,-37.),(464,.00175,-1.,4.,-52.),(465,.00216,-2.,4.,-55.),(466,.004,-3.,5.,-54.),(468,.018,-6.,14.,-62.),(470,.044,-8.,22.,-76.),(471,.064,-11.,23.,-88.)],f)
    rot=R(p,b,r)
    pos=ray(u,v,z+.00735)-rot@V((0.,.0088,.00735))
    return pos,rot
def cable(c,n,a,b,m,rad,wobble=.0,pay=.0):
    t=np.linspace(0.,1.,52)
    p=sweep([(0.0015*cos(i*31.0+n)*wobble,.0015*sin(i*25.+n)*wobble+.005*i*(1.-i)*pay,i) for i in t],rad*(.843+.143*np.sin(37.*t+n)+.107*np.cos(93.*t+n)),6)
    s=mesh(c,'Filament %02d'%n,p,rings(len(p),6),m)
    for f in a.keys():
        h=V(b[f])-V(a[f]);tx(s,f,V(a[f]),unit(h).to_track_quat('Z','Y'),(1.,1.,max(.001,h.length)))
    linear(s);show(s,min(a),max(a))
    return s
def pull(sc,cam):
    c=coll(sc,'07   /   Brushed gate   ·   concrete and curled rail')
    cam.location=eye;cam.rotation_euler=Q.to_euler()
    cam.data.lens=fx*.0375;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=6.35
    cam.data.dof.focus_distance=(A-eye).length-.0037
    grit=mat('Traces   /   Sealer',(.115,.052,.026),.192,.565,.72,.000344,1074.,.08)
    g=grit.node_tree;tex=g.nodes.new('ShaderNodeTexImage');tex.location=(-922,658);tex.extension='MIRROR'
    img=bpy.data.images.load(str(HERE/'reference'/'Gravel.jpg'));img.pack();tex.image=img
    g.links.new(tex.outputs[0],g.nodes.get('Principled BSDF').inputs[0])
    fine=g.nodes.new('ShaderNodeBump');fine.location=(-244,-170);fine.inputs['Distance'].default_value=.0022;fine.inputs['Strength'].default_value=.67
    g.links.new(tex.outputs[0],fine.inputs['Height']);g.links.new(g.nodes.get('Bump').outputs[0],fine.inputs['Normal'])
    g.links.new(fine.outputs[0],g.nodes.get('Principled BSDF').inputs['Normal'])
    rng=np.random.default_rng(1245)
    nx=193;ny=157
    x,y=np.meshgrid(np.linspace(-.198,.262,nx),np.linspace(-.16,.192,ny))
    z=.000064*rng.standard_normal(x.shape)+.000112*np.sin(x*213.1)*np.cos(y*135)
    shape=np.stack([x+A.x,y,z],axis=-1)
    faces=[(a,a+1,a+nx+1,a+nx) for j in range(ny-1) for i in range(nx-1) for a in [nx*j+i]]
    rock=mesh(c,'Slab   /   Pitted granite',shape,faces,grit)
    me=rock.data;uv=me.uv_layers.new(name='Seal   /   grit swatch')
    coords=np.stack([x/.251+.21,y/.238+.456],axis=-1).reshape(-1,2)
    uv.data.foreach_set('uv',coords[np.asarray(faces,dtype=np.int32).ravel()].astype('f').ravel())
    steel=mat('Track   /   raised iron',(.043,.038,.031),.74,.464,1.,.00023,1384.)
    brass=mat('Track   /   wear strips',(.132,.059,.034),.69,.422,1.,.00013,1461.)
    resin=mat('Track   /   rubber',(.011,.009,.008),.053,.64,.73,.00015,1914.)
    q=R(0.,0.,-21.6)
    for i,(x0,z0,w,h,m) in enumerate([(-.116,.009,.117,.025,resin),(-.101,.02,.064,.007,steel),(-.076,.024,.007,.006,brass),(-.069,.015,.005,.022,steel),(-.058,.007,.005,.013,steel),(-.089,.025,.002,.005,brass),(-.134,.031,.035,.027,resin)]):
        board(c,'Channel   /   %02d'%i,A+q@V((x0,0.,z0)),(w,.645,h),m,q,.00064)
    for x0 in [-.083,-.095]:
        for j in range(-4,4):board(c,'Block',A+q@V((x0,j*.046,.024)),(.009,.04,.005),resin,q,.00064)
    board(c,'Shoe',A+q@V((-.101,-.082,.052)),(.063,.073,.069),resin,q,.009)
    # Debris and spalls broken into two-sided asymmetric gravel chips.
    for j,(color,count) in enumerate([((.067,.036,.022),641),((.12,.075,.044),516),((.054,.053,.043),339)]):
        v=[];fu=[]
        for i in range(count):
            x,y=rng.uniform([-.114,-.119],[.203,.135]);w=.000175+rng.exponential(.000621)
            if x*x+y*y<.0006:w*=.28
            if i in [0,1,2]:w*=2.28
            start=len(v);z=rng.uniform(.35,.66)*w
            for k in range(6):
                a=k*pi/3.+.201*rng.normal()
                v.append((A.x+x+w*cos(a),y+w*.756*sin(a),-.0001))
                fu.append((start+k,start+(k+1)%6,start+6))
            v.append((A.x+x+.261*w,y+.13*w,z))
        mesh(c,'Shale   /   %d'%j,v,fu,mat('Shard '+str(j),color,.043,.63,.67,.00015,1357.),smooth=False)
    lamp(c,'Sodium key',A+V((.062,-.227,.276)),A,.931,.43,(1.,.659,.461),.112)
    lamp(c,'Window edge',A+V((.034,.344,.224)),A,1.053,.286,(.53,.738,.969),.057)
    lamp(c,'Traveller',A+V((.333,.043,.153)),A,.337,.164,(1.,.843,.724),.075)
    for o in list(c.objects):show(o,456,471)
    web=mat('Cable   /   pearl silk',(.524,.551,.568),.332,.345,.27,.000011,2141.,.35)
    for j in range(5):
        a={};b={}
        for f in range(459,471):
            p,r=seat(f);a[f]=p+r@V((.0031*(j-2),.0032*(j%3-1),.00727))
            b[f]=ray(1211.+j*37.6,-126.+j*11.3,.11+.014*j)
        cable(c,j,a,b,web,.000273 if j==0 else .000093,.179*j,1.12*j)
    return web

