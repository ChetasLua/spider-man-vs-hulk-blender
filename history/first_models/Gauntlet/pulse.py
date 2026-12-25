"""Fast geometric filament cage. Native shape keys give three independent discharges."""
from forge import *
import numpy as np

def pulse_paths(chunk,kind,seed):
    # Four repeatable states retain connectivity and preserve contact points.
    rng=np.random.default_rng(seed)
    idx=np.random.default_rng(108)
    out=[];faces=[]
    for j in range(31 if kind=='arc' else 27):
        pts=29 if kind=='arc' else 3;ring=4
        f=np.linspace(0,1,pts)
        if kind=='arc':
            if j<11:
                a=np.linspace(-1.07,1.07,pts)
                y=idx.uniform(-69,69)+idx.uniform(-14,14)*np.sin(f*5)
                x=154+78*np.cos(a)+8*np.sin(pi*f)**1.5
                z=73*np.sin(a)
                width=idx.uniform(.28,.96)
            elif j<20:
                a=idx.uniform(-.965,.965)
                y=np.linspace(-64,64,pts)
                x=154+75*cos(a)+9*np.sin(pi*f)
                z=np.full(pts,69*sin(a))
                width=idx.uniform(.34,.89)
            else:
                a=idx.uniform(-.95,.95)
                y=idx.choice([-1,1])*idx.uniform(45,65)+np.sin(2.35*f)*idx.uniform(-42,42)
                x=155+76*np.cos(a+f*idx.uniform(-.18,.4))+39*f
                z=np.full(pts,73*sin(a))+f*idx.uniform(-39,39)
                width=idx.uniform(.15,.493)
            p=np.column_stack((x,y,z))
            d=rng.normal(0,1,(pts,3))
            walk=np.cumsum(d,axis=0)-f[:,None]*d.sum(axis=0)
            p+=(walk*2.72+rng.normal(0.,3.5,p.shape))*np.sin(f*pi)[:,None]**.48
            r=width*(.68+.66*rng.random(pts))*(1-f*.52 if j>19 else 1.)
        else:
            t=idx.uniform(-1.23,1.23)
            q=np.array([154+82*cos(t),idx.uniform(-66,66),81*sin(t)])
            ang=rng.normal(0.,1.,3)
            ang[0]+=.52;ang[2]+=.36
            base=q+ang*rng.uniform(4,33)
            p=base+ang*f[:,None]*rng.uniform(2.,10.2)
            r=np.array([.051,.283,.055])
        t=np.gradient(p,axis=0)
        t/=np.maximum(1.e-8,np.linalg.norm(t,axis=-1,keepdims=True))
        a=np.cross(t,[.973,0.,.233])
        a/=np.maximum(1.e-8,np.linalg.norm(a,axis=-1,keepdims=True))
        b=np.cross(t,a)
        phi=np.linspace(0,TAU,ring,endpoint=False)[None,:,None]
        q=(p-np.array(chunk))[:,None,:]+(a[:,None,:]*np.sin(phi)+b[:,None,:]*np.cos(phi))*r[:,None,None]
        n=len(out);out.extend((q.reshape(-1,3)*MM).tolist())
        if seed==539:
            for l in range(pts-1):
                for k in range(ring):
                    a=n+l*ring+k;b=n+l*ring+(k+1)%ring
                    faces.append((a,b,b+ring,a+ring))
    return out,faces
def electricity(c,root,moving,hot,spark):
    pivot=(220,0,0)
    hub=empty('GX • plasma origin',c,moving,pivot,14)
    for j in range(3):
        drive(hub,'scale',j,root,'max(.000001,min(1.,charge*3.4))',['charge'])
    for kind,ma in [('arc',hot),('spark',spark)]:
        name='50 | Emitter • '+('branching arc' if kind=='arc' else 'spatter')
        p,f=pulse_paths(pivot,kind,539)
        m=bpy.data.meshes.new(name);m.from_pydata(p,[],f);m.materials.append(ma);m.update()
        o=bpy.data.objects.new(name,m);c.objects.link(o);o.parent=hub
        o.shape_key_add(name='Basis')
        for j in range(3):
            a,_=pulse_paths(pivot,kind,190+j*487)
            k=o.shape_key_add(name='Strike %d'%(j+1),from_mix=False)
            k.data.foreach_set('co',np.asarray(a,dtype='f').ravel())
            # No Python handlers; linear, explicitly keyed samples at source frames.
            for start,end in [(2260,2340),(2530,2817)]:
                for frame in range(start,end+1):
                    k.value=1. if (frame-start)%4==j+1 else 0.
                    k.keyframe_insert(data_path='value',frame=frame)
        drive(o,'hide_render',None,root,'charge<0.012',['charge'])
    for j,y in enumerate([-.049,.047]):
        l=point('GX • corona '+str(j+1),c,(.246,y,.019*(1.-2*j)),0.,.043,(.046,.924,1.),moving)
        drive(l.data,'energy',None,root,'4.4*pow(charge,2.6)',['charge'])

