"""Art-directed wirework, falling lintels, graded bursts and orbital ejecta for the four aerial beats."""
from math import sqrt,sin,cos,radians,pi,exp
import json
from flight import *
import heights as ht
from atelier import *
rec={r['frame']:r for r in json.loads((here/'blocking.json').read_text())}
def filament(c,label,frames,pts,rad,material,taper=1.0,smooth=False):
    # Direct keyframes on the spline coordinates, no handlers.
    start,end=frames[0],frames[-1]
    dat=bpy.data.curves.new(label,'CURVE');dat.dimensions='3D';dat.bevel_depth=rad
    dat.bevel_resolution=1;dat.resolution_u=3;dat.use_fill_caps=True;dat.materials.append(material)
    spl=dat.splines.new('POLY');size=len(pts[0]);spl.points.add(size-1)
    for j,p in enumerate(spl.points):
        p.radius=(1.-j/(size-1))*(1.-taper)+taper
        for f,q in zip(frames,pts):
            p.co=(*q[j],1.)
            p.keyframe_insert(data_path='co',frame=int(f))
    o=obj(label,dat,c);gate(o,start,end);return o
def webstrand(c,f0,f1,name,base,wrist,offset,width,wire,shape):
    points=[];frames=list(range(f0,f1+1))
    ph=U(0,pi*2)
    for f in frames:
        start=wpoint(f,rec[f][wrist])+Vector(offset)
        end=Vector(base)
        t=(f-f0)/(f1-f0)
        if name.startswith('Ejection'):end=start.lerp(end,min(1.,.037+t*3.6))
        v=end-start;n=Vector((0,0,1)).cross(v).normalized();b=v.cross(n).normalized()
        pts=[]
        for j in range(23):
            a=j/22;phase=a*41.-t*31.+ph
            p=start.lerp(end,a)+sin(a*pi)*(b*(.011*sin(phase)+.005*sin(phase*.4))+n*.012*cos(phase))
            p+=Vector((0.,0.,-shape*(1.-t)*4.*a*(1.-a)))
            pts.append(p)
        points.append(pts)
    filament(c,name,frames,points,width,wire,.57)
def webbing(c):
    wire=solid('Silk   /   specular thread',(.698,.72,.737),.19,.21)
    glint=glow('Silk   /   glints',(.663,.794,.869),1.24)
    for i in range(12):
        a=U(-7.,7.);z=U(-10.,4.8)
        if abs(a)<2.35:a+=5.
        pts=[];fs=list(range(2188,2228))
        offset=Vector((U(-.4,.45),U(-.16,.51),U(-1.11,.46)))
        for f in fs:
            p=wpoint(f,rec[f]['giant']+np.array(offset))
            r=Vector((a,-.55,z))
            t=(f-2188)/39
            nodes=[]
            for j in range(13):
                u=j/12
                nodes.append(p.lerp(r,u)+4.*u*(1.-u)*Vector((.016*sin(j*1.63+f*.33),.021*cos(f*.51+j),-.16*(1.-t)+.012*sin(f*.74+j))))
            pts.append(nodes)
        filament(c,'Restraint   /   %02d'%i,fs,pts,U(.0048,.011),glint if i%4==0 else wire,.28)
    for i in range(11):
        off=Vector((U(-.596,.43),U(-.09,.47),U(-1.34,.21)))
        origin=Vector((U(-244.,-235.),U(-1.46,-.17),U(-13.,4.3)))
        fs=list(range(2292,2311));pts=[]
        for f in fs:
            v=wpoint(f,Vector(rec[f]['giant'])+off)
            nodes=[]
            for j in range(13):
                a=j/12
                nodes.append(v.lerp(origin,a)+Vector((.044*cos(.26*f+j*.7),.076*sin(j*.6),-.61))*sin(pi*a))
            pts.append(nodes)
        filament(c,'Scraped   /   %02d'%i,fs,pts,U(.0029,.0066),wire,.63)
    for i in range(4):
        webstrand(c,2266,2286,'Ejection   /   pivot',(281.1,17.4+i*.09,98.65+i*.04),'lead',
                  (U(-.02,.02),U(-.02,.02),U(-.02,.02)),U(.0022,.0068),glint if i%2==1 else wire,.24)
    for i in range(3):
        webstrand(c,2325,2339,'Ejection   /   catch',(511.0,.73+i*.17,1.726+i*.02),'lead',
                  (U(-.012,.012),U(-.009,.009),U(-.012,.012)),U(.0033,.0086),glint if i==0 else wire,.082)
def broken(c):
    # Larger fragments tumble at different distances rather than sharing the screen move.
    for shot,(start,end) in ranges.items():
        if shot==46:
            crossing(c);continue
        total={45:116,47:78,48:155}[shot]
        for k in range(total):
            moment=I(start,end)
            if shot==45:
                px=U(-18.,476.);py=U(-22.,180.);dist=U(3.85,18.)
                dims=U(.045,.62);a=U(-2.3,2.1);z=U(-6.8,.25)
            elif shot==47:
                px=U(85.,508.);py=U(-66.,164.);dist=U(3.,18.)
                dims=U(.024,.32);a=U(-3.4,3.5);z=U(-4.8,1.46)
            else:
                px=U(-128.,590.);py=U(-72.,213.);dist=U(4.8,18.)
                dims=U(.03,.56);a=U(-4.8,.45);z=U(-5.8,.28)
                if k<103:
                    moment=I(2321,2340);px=U(344.,540.);py=U(10.,223.);dist=U(5.1,10.1)
                    dims=U(.04,.48);a=U(-7.,-2.6);z=U(-6.2,1.5)
            pos=unproject(moment,px,py,dist)
            speed=Vector((a,U(-3.3,.43),z))
            part=Batch('Fall    /    %02d — %03d'%(shot,k),c)
            if k%13==0:
                part.box((0,0,0),(dims*.41,dims*.17,dims*1.6),C([ht.coolsteel,ht.alum,ht.precast]))
            else:
                part.chip((0,0,0),(dims*U(.64,1.37),dims*U(.33,1.17),dims*U(.42,1.16)),
                          C([ht.concrete,ht.precast,ht.basalt,ht.erosion,ht.sandstone]),None,I(4,8))
            ob=part.finish()
            startvis=start
            if shot==48 and k<103:startvis=2318+int(.18*k)%8
            gate(ob,startvis,end)
            spin=Vector((U(-5.2,5.2),U(-3.45,4.32),U(-4.41,4.56)))
            init=Vector((R()*pi,R()*pi,R()*pi))
            for f in range(start-1,end+7,5):
                t=(f-moment)*1001./24000.
                ob.location=pos+speed*t+Vector((0,0,-4.901*t*t));key(ob,'location',f)
                ob.rotation_euler=init+spin*t;key(ob,'rotation_euler',f)
    # A slab cuts across the lens as Spider-Man leaves frame; broken uprights in the near field.
    for k,(f,px,py,d,w) in enumerate([(2194,310,88,11.7,2.35),(2212,308,108,11.,2.54),(2326,376,31,5.24,1.3),(2330,159,109,5.11,1.24),(2334,246,106,4.81,1.38),(2338,366,130,5.7,1.53)]):
        n=nshot(f);a,b=ranges[n]
        g=Batch('Sheared slab    /    %02d'%k,c)
        g.box((0,0,0),(w,w*.637,w*.17),ht.concrete)
        g.box((0,0,w*.093),(w*.963,w*.61,w*.046),ht.precast)
        for r in range(16):g.chip((U(-.45,.45)*w,U(-.26,.29)*w,.094*w),
                        (U(.118,.28)*w,U(.04,.26)*w,U(.042,.201)*w),
                        C([ht.precast,ht.concrete,ht.basalt]),(R(),R(),R()),5)
        for r in range(4):
            p=Vector((w*U(-.53,.53),w*U(-.31,.31),w*.15))
            g.pole(p,p+Vector((U(-.13,.31),U(-.33,.32),U(.11,.58))),.009,.007,ht.rod)
        ob=g.finish();gate(ob,max(a,f-6),min(b,f+7))
        for h in range(f-8,f+10,2):
            dt=h-f;h2=max(a,min(b,h));p=unproject(h2,px+dt*(-18 if n==48 else 12),py+dt*16.,d-.08*dt)
            ob.location=p;ob.rotation_euler=(.42+dt*.09,.21+dt*.083,-.36+dt*.063)
            key(ob,'location',h);key(ob,'rotation_euler',h)
def crossing(c):
    # Art-directed steel beam with cross struts; keyed to wipe the midair somersault.
    steel=Batch('Displaced   /   steel panel',c,.016)
    for side in [-1.,1.]:
        steel.box((side*.752,0,0),(.167,.26,8.3),ht.coolsteel)
        steel.box((side*.53,0.,0.),(.435,.17,8.),ht.concrete)
        steel.box((side*.267,-.036,0.),(.12,.256,8.29),ht.erosion)
    for i in range(13):
        z=-3.9+i*.65;steel.box((0,0,z),(1.653,.27,.042),ht.sill)
        if i%3!=0:steel.box((0,.064,z+.18),(.516,.054,.4),ht.concrete)
    obj1=steel.finish();gate(obj1,2236,2279)
    path=[(2236,213,179,15.,-62.),(2244,254,132,11.6,-51.),(2249,295,73,7.8,-40.),
          (2254,295,55,9.5,-37.),(2258,353,71,12.35,-44.),(2263,388,42,12.1,-48.),
          (2271,100,54,7.5,-32.),(2279,-98,138,6.1,-13.)]
    for f in range(2235,2280):
        px,py,d,tilt=interp(f,path);p,q,_=shoot(f)
        obj1.location=unproject(f,px,py,d)
        obj1.rotation_mode='QUATERNION'
        obj1.rotation_quaternion=q@Quaternion((0.,1.,0.),radians(tilt))@Quaternion((0.,0.,1.),.38*sin(.241*f))
        key(obj1,'location',f);key(obj1,'rotation_quaternion',f)
    for k in range(70):
        f=I(2230,2290);d=U(3.,19.)
        pos=unproject(f,U(-72.,510.),U(-24.,224.),d)
        splinter=Batch('Rivet   /   %02d'%k,c)
        w=U(.032,.184)
        splinter.chip((0,0,0),(w*.72,w,w*.62),C([ht.rod,ht.concrete,ht.alum]),None,5)
        ob=splinter.finish();gate(ob,2228,2291)
        for g in [2227,f,2292]:
            dt=(g-f)/24.
            ob.location=pos+Vector((dt*.72,.43*dt,-dt*3.3));ob.rotation_euler=(k+2*dt,k*.81+dt*.28,1.32*dt)
            key(ob,'location',g);key(ob,'rotation_euler',g)
def discharge(c):
    hot=glow('Arc   /   core',(1.,.981,.823),21.)
    ion=glow('Arc   /   cyan',(.031,.826,1.),12.)
    mist=glow('Arc   /   wake',(.16,.688,.931),5.1)
    flash=ht.light(c,'Coil   /   spill','POINT',(0,0,0),0.,(.052,.764,1.),.43)
    cue=[(2282,2.),(2285,34.),(2288,353.),(2291,1306.),(2292,117.),(2305,162.),(2308,328.),(2309,761.),(2311,1833.),(2312,1450.),(2314,478.),(2318,126.),(2322,73.),(2326,0.)]
    for f in range(2281,2328):
        flash.location=wpoint(f,rec[f]['gx']);flash.data.energy=float(interp(f,cue)[0])
        key(flash.data,'energy',f);key(flash,'location',f)
    for start,end,peak,length,number in [(2284,2291,2291,.61,16),(2292,2308,2306,.41,15),(2309,2310,2310,1.14,23),(2311,2318,2313,1.94,32),(2319,2324,2320,.82,11)]:
        for index in range(number):
            theta=2.*pi*index/number+U(-.19,.19);d=Vector((cos(theta),U(-.42,.42),sin(theta)))
            color=C([ion,ion,hot,mist]);w=U(.002,.012)
            fs=list(range(start,end+1));pts=[];factor=U(.31,1.1)
            for f in fs:
                orig=Vector(rec[f]['gx'])
                if start>=2311:orig=orig.lerp(Vector(rec[f]['giant']),min(1.,.053+(f-2311)*.15))
                gain=.16+.84*exp(-((f-peak)/max(1.,.43*(end-start+1)))**2)
                run=d*length*gain*factor*U(.78,1.21)
                path=[]
                for j in range(10):
                    jitter=Vector((U(-1.,1.),U(-1.,1.),U(-1.,1.)))*length*.054*gain*(1 if j else .08)
                    path.append(wpoint(f,orig+run*(j/9.)+jitter))
                pts.append(path)
            filament(c,'Plasma    /    %04d.%02d'%(start,index),fs,pts,w,color,.07)
    # Transient cloud around the fist: a finite, animated volume with no front-facing cards.
    m,t,out=ht.ntmat('Corona   /   glowing vapour')
    co=node(t,'TexCoord',-880,420).outputs['Generated']
    mi=node(t,'VectorMath',-681,276,{0:co,1:(.5,.5,.5)});mi.operation='DISTANCE'
    fall=ramp(t,-431,291,[(0.,.79),(.07,.54),(.21,.18),(.426,0.)],mi.outputs['Value'],'EASE')
    num=tex(t,-656,-39,co,5.2,6,.63)
    emissivity=op(t,'MULTIPLY',-116,321,op(t,'MULTIPLY',-307,124,fall,num),12.8)
    vol=node(t,'VolumePrincipled',155,215,{'Emission Strength':emissivity,'Emission Color':(.017,.848,1.,1.),'Density':.02,'Color':(.12,.62,.84,1.)})
    t.links.new(vol.outputs[0],out.inputs['Volume'])
    volume=Batch('Air   /   concussion',c);volume.box((0,0,0),(1,1,1),m)
    orb=volume.finish();gate(orb,2284,2327);orb.display_type='WIRE'
    for f in range(2283,2329):
        orig=Vector(rec[f]['gx'])
        if f>2311:orig=orig.lerp(Vector(rec[f]['giant']),min(.96,.053+(f-2311)*.157))
        orb.location=wpoint(f,orig);q=interp(f,cue)[0];radius=.07+np.sqrt(q)*.064
        orb.scale=(radius,.46*radius,radius);key(orb,'location',f);key(orb,'scale',f)

