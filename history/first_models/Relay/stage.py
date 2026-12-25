"""Independent S39 and S41 timing and staging. Units: metres; 960x540 source coordinates.
These coordinates describe the analyzed motion of the user's uploaded film. No video inputs.
"""
import sys,math,json,bpy,bmesh,numpy as np
from pathlib import Path
from mathutils import Matrix as M,Vector as V,Euler,Quaternion
from math import sin,cos,pi,radians as rad
ROOT=Path(__file__).resolve().parent
X=V((1.,0.,0.));Y=V((0.,1.,0.));Z=V((0.,0.,1.));O=V((0.,0.,0.))
S39=range(1924,1959);S41=range(1985,2028)
def color(t):return tuple(t)+(1.,)
def unit(q):return V(q).normalized()
def clamp(x):return min(max(float(x),0.),1.)
def smooth(x):x=clamp(x);return x*x*(3.-2.*x)
def R(x=0.,y=0.,z=0.):return Euler(tuple(map(rad,(x,y,z))),'XYZ').to_matrix()
def I(rows,f):
    if f<=rows[0][0]:return np.asarray(rows[0][1:],float)
    for a,b in zip(rows,rows[1:]):
        if f<=b[0]:
            u=(f-a[0])/(b[0]-a[0]);return (1.-u)*np.asarray(a[1:])+u*np.asarray(b[1:])
    return np.asarray(rows[-1][1:],float)
def coll(sc,name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
def ob(c,n,data=None,parent=None):
    q=bpy.data.objects.new(n,data);c.objects.link(q);q.parent=parent
    if data==None:q.empty_display_size=.037
    return q
def mesh(c,n,v,f,m=None,parent=None,smooth=True):
    me=bpy.data.meshes.new(n)
    me.from_pydata(np.asarray(v).reshape(-1,3).tolist(),[],f)
    if m:me.materials.append(m)
    me.update(calc_edges=True)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
    return ob(c,n,me,parent)
def rings(a,b,flip=False,cap=True):
    r=[]
    for j in range(a-1):
        for i in range(b):
            x=b*j+i;y=b*j+(i+1)%b
            r.append((x,y,y+b,x+b))
    if cap:r.extend([tuple(reversed(range(b))),tuple(range((a-1)*b,a*b))])
    return [tuple(reversed(p)) for p in r] if flip else r
def tx(o,f,p=None,r=None,scale=None):
    if p is not None:o.location=p;o.keyframe_insert(data_path='location',frame=f)
    if r is not None:
        q=r.to_quaternion() if isinstance(r,M) else r.copy()
        o.rotation_mode='QUATERNION'
        if q.dot(o.rotation_quaternion)<0:q.negate()
        o.rotation_quaternion=q;o.keyframe_insert(data_path='rotation_quaternion',frame=f)
    if scale is not None:
        o.scale=(scale,)*3 if isinstance(scale,(float,int)) else scale;o.keyframe_insert(data_path='scale',frame=f)
def linear(o):
    if o.animation_data and o.animation_data.action:
        for c in o.animation_data.action.fcurves:
            for k in c.keyframe_points:k.interpolation='LINEAR'
def show(o,a,b):
    for f,state in [(a-1,True),(a,False),(b,False),(b+1,True)]:
        o.hide_render=state;o.keyframe_insert(data_path='hide_render',frame=f)
        o.hide_viewport=state;o.keyframe_insert(data_path='hide_viewport',frame=f)
def mat(n,rgb,metal=.0,rough=.56,noise=.0,amp=.000028,freq=1763.,coat=.0):
    if n in bpy.data.materials:return bpy.data.materials[n]
    m=bpy.data.materials.new(n);m.diffuse_color=color(rgb);m.use_nodes=True
    tree=m.node_tree;w=tree.links.new;bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=color(rgb)
    bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    bs.inputs['Coat Weight'].default_value=coat
    bs.inputs['Specular IOR Level'].default_value=.326
    def node(k,x,y):
        a=tree.nodes.new('ShaderNode'+k);a.location=(x,y);return a
    if noise:
        tc=node('TexCoord',-1611,237)
        q=node('TexNoise',-1341,237)
        q.inputs['Scale'].default_value=42.;q.inputs['Detail'].default_value=6.36;q.inputs['Roughness'].default_value=.717
        w(tc.outputs['Object'],q.inputs['Vector'])
        ramp=node('ValToRGB',-953,311)
        for e,p,v in zip(ramp.color_ramp.elements,[.29,.705],[1.-.69*noise,1.+.659*noise]):
            e.position=p;e.color=color([a*v for a in rgb])
        w(q.outputs[0],ramp.inputs[0]);w(ramp.outputs[0],bs.inputs['Base Color'])
        d=node('TexNoise',-1366,-134);d.inputs['Scale'].default_value=freq;d.inputs['Detail'].default_value=3.6
        d.inputs['Roughness'].default_value=.671;w(tc.outputs['Object'],d.inputs[0])
        b=node('Bump',-462,-87);b.inputs['Distance'].default_value=amp;b.inputs['Strength'].default_value=.52*noise
        w(d.outputs[0],b.inputs['Height']);w(b.outputs[0],bs.inputs['Normal'])
        v=node('MapRange',-835,35)
        v.inputs[1].default_value=.167;v.inputs[2].default_value=.792
        v.inputs[3].default_value=max(.04,rough-.141*noise);v.inputs[4].default_value=min(.969,rough+.214*noise)
        w(d.outputs[0],v.inputs[0]);w(v.outputs[0],bs.inputs['Roughness'])
    return m
def board(c,n,p,dims,m,rot=None,bev=.003,parent=None):
    x,y,z=[a*.5 for a in dims]
    v=[(i,j,k) for k in (-z,z) for i,j in [(-x,-y),(x,-y),(x,y),(-x,y)]]
    q=mesh(c,n,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,parent,False)
    q.location=p
    if rot is not None:q.rotation_euler=rot.to_euler()
    if bev:b=q.modifiers.new('Rim','BEVEL');b.width=bev;b.segments=3
    return q
def sweep(points,rr,n=6):
    p=np.asarray(points,float);axes=np.gradient(p,axis=0)
    u=np.eye(3)[np.argmin(abs(axes[0]))]
    a=2.*pi*np.arange(n)/n;v=[]
    for j,(c,d) in enumerate(zip(p,axes)):
        d=d/max(1e-8,np.linalg.norm(d))
        u=u-d*np.dot(u,d);u=u/max(1e-8,np.linalg.norm(u));s=np.cross(d,u)
        size=rr[j] if np.ndim(rr) else rr
        v.append(c+size*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*s))
    return np.asarray(v)
def lamp(c,n,loc,to,energy,w,rgb,h=None):
    d=bpy.data.lights.new(n,'AREA');d.energy=energy;d.size=w;d.color=rgb
    if h:d.shape='RECTANGLE';d.size_y=h
    q=ob(c,n,d);q.location=loc;q.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler()
    return q
def append(sc,src,key):
    with bpy.data.libraries.load(str(src),link=False) as (a,b):
        assert key in a.collections,(key,a.collections)
        b.collections=[key]
    c=b.collections[0];sc.collection.children.link(c);return c
# Observed centres on the timing guide. Each row covers one film frame.
TAKE_A=[
(319,258),(373,251),(417,234),(476,211),(516,205),(514,222),(459,225),
(411,239),(389,257),(400,273),(387,287),(374,299),(369,281),(368,245),
(365,229),(352,233),(348,241),(351,221),(350,193),(355,183),(367,184),
(389,197),(426,222),(466,257),(493,292),(485,313),(452,333),(424,331),
(437,332),(399,298),(344,258),(262,194),(209,168),(174,155),(146,163)]
TAKE_B=[
(564,305),(554,306),(555,312),(566,329),(562,341),(558,354),(554,365),
(547,362),(541,357),(520,317),(483,263),(452,219),(433,187),(440,179),
(448,177),(466,150),(491,148),(529,181),(565,201),(554,176),(534,156),
(534,166),(547,193),(556,221),(547,237),(548,251),(548,264),(542,272),
(534,268),(530,263),(538,268),(545,282),(547,305),(562,289),(567,281),
(562,265),(535,242),(487,226),(439,210),(416,181),(429,163),(467,171),(494,192)]
# Distance to contact, tilt along spine, lateral swing, horizon, shutter.
LENS_A=[(1924,.499,24.,-5.,-8.,.469),(1926,.521,27.,-4.,-6.,.431),(1928,.578,31.,2.,-2.,.372),
(1930,.59,33.,7.,4.,.517),(1933,.638,31.,11.,5.,.413),(1935,.668,28.,12.,8.,.44),
(1937,.704,27.,9.,9.,.366),(1939,.733,30.,5.,5.,.241),(1940,.716,31.,4.,4.,.304),
(1942,.56,28.,.0,-1.,.462),(1944,.419,27.,-5.,-5.,.326),(1946,.45,21.,-8.,-9.,.509),
(1948,.478,18.,-9.,-16.,.361),(1950,.429,17.,-8.,-15.,.43),(1952,.451,22.,-6.,-12.,.473),
(1954,.486,23.,-1.,-8.,.477),(1956,.532,26.,1.,-6.,.342),(1958,.551,27.,4.,-2.,.298)]
LENS_B=[(1985,.526,29.,-2.,6.,.269),(1988,.544,31.,-6.,7.,.197),(1992,.58,32.,-8.,5.,.319),
(1994,.512,30.,-9.,1.,.52),(1997,.472,24.,-4.,-6.,.396),(2000,.447,21.,2.,-9.,.28),
(2003,.402,25.,6.,-4.,.263),(2005,.441,24.,9.,-1.,.414),(2008,.487,27.,7.,1.,.341),
(2011,.484,32.,5.,3.,.224),(2015,.488,32.,2.,5.,.247),(2017,.469,29.,-2.,7.,.331),
(2019,.454,26.,-6.,7.,.294),(2021,.438,27.,-8.,4.,.488),(2024,.471,32.,-8.,.0,.263),
(2027,.486,29.,-4.,-4.,.39)]
class View:
    def __init__(self,f):
        self.f=f;self.first=f<1985;self.fx=812.
        u,v=(TAKE_A[f-1924] if self.first else TAKE_B[f-1985])
        self.target=(u,v)
        d,p,y,h,sh=I(LENS_A if self.first else LENS_B,f)
        self.d=d;self.rot=R(p,y,h);self.shutter=sh;self.h=h
        x,z=u,v
        if f<1928:
            x,z=I([(1924,424,284),(1926,457,248),(1928,516,205)],f)
        if 1952<=f<=1958:
            x,z=I([(1951,424,331),(1952,469,324),(1954,523,295),(1956,557,298),(1958,532,253)],f)
        self.eye=V((0.,0.,.0039))-self.vector(x,z,d)
    def vector(self,x,y,d):return self.rot@V(((x-480.)*d/self.fx,(270.-y)*d/self.fx,-d))
    def ray(self,x,y,d):return self.eye+self.vector(x,y,d)
    def plane(self,x,y,z):
        v=self.vector(x,y,1.)
        return self.eye+v*((z-self.eye.z)/v.z)
    def xy(self,p):
        v=self.rot.transposed()@(V(p)-self.eye)
        return [480.-v.x*self.fx/v.z,270.+v.y*self.fx/v.z,-v.z]
VIEWS={f:View(f) for f in [*S39,*S41]}
def camera(sc,times):
    sc.render.engine='CYCLES';sc.cycles.samples=14;sc.cycles.max_bounces=4;sc.cycles.glossy_bounces=2
    sc.cycles.diffuse_bounces=1;sc.cycles.sample_clamp_indirect=4.
    sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.use_adaptive_sampling=True
    sc.render.fps=24;sc.render.fps_base=1.001
    sc.render.resolution_x=3840;sc.render.resolution_y=2160;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=14
    sc.render.use_border=True;sc.render.use_crop_to_border=False
    sc.render.border_min_y=278/2160.;sc.render.border_max_y=1882/2160.
    sc.render.use_motion_blur=True
    sc.render.filepath='//Frames/'
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0.
    sc.frame_start=times[0];sc.frame_end=times[-1]
    a=times==S39
    c=coll(sc,'00   /   Eyeline')
    d=bpy.data.cameras.new('Helm | optical field')
    d.lens=812.*36/960.;d.sensor_fit='HORIZONTAL';d.sensor_width=36.;d.clip_start=.0017;d.display_size=.038;d.passepartout_alpha=1.
    cam=ob(c,'S39 | First seat' if a else 'S41 | Second attempt',d);sc.camera=cam
    for f in times:
        v=VIEWS[f];tx(cam,f,v.eye,v.rot);sc.render.motion_blur_shutter=v.shutter
        sc.render.keyframe_insert(data_path='motion_blur_shutter',frame=f)
    linear(cam)
    marks=[(1924,'Amber'),(1928,'Touch'),(1933,'Seat'),(1935,'Let go'),(1941,'Warning box'),(1943,'Failure'),(1947,'Palm'),(1952,'Lift'),(1958,'Cut')] if a else [
        (1985,'Second try'),(1992,'Lift'),(1998,'Warning box'),(2002,'Failure'),(2005,'Timer'),(2018,'Press'),(2024,'Jolt'),(2027,'Cut')]
    for f,n in marks:sc.timeline_markers.new(n,frame=f)
    return cam

