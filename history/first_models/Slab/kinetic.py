"""Common FK bake for the project's 49-bone doubles. All external points in metres."""
from pathlib import Path
import bpy,sys,math
import numpy as np
from mathutils import Matrix,Vector,Quaternion
from math import radians
V=Vector
X=V((1.,0.,0.));Y=V((0.,1.,0.));Z=V((0.,0.,1.))
O=V((0.,0.,0.))
LIB=Path(__file__).resolve().parent.parent/'Standoff'/'Standoff.blend'
def side(s):return '.L' if s>0 else '.R'
def axis(d):return V(d).normalized()
def orthogonal(d,pole):
    d=axis(d);v=V(pole);a=v-d*d.dot(v)
    if a.length<1.e-4:a=d.cross(V((.397,.821,.559)))
    return a.normalized()
def frame(d,x):
    z=axis(d);u=orthogonal(z,x);return Matrix((u,z.cross(u),z)).transposed()
def rotate(direction,amount):return Quaternion(axis(direction),radians(float(amount))).to_matrix()
def chain(a,b,p,L1,L2):
    """Analytic two-link elbow. Out-of-reach targets share the remaining strain."""
    du=b-a;d=du.length;u=du.normalized()
    pole=orthogonal(u,p-a)
    z=(L1*L1-L2*L2+d*d)/(2*max(.0001,d))
    t=math.sqrt(max(.0001,L1*L1-z*z))
    return a+u*z+pole*t
class Cast:
    def __init__(self,sc,name,scale=1.,number='01',source=LIB):
        self.name=name;self.scale=scale
        with bpy.data.libraries.load(str(source),link=False) as (a,b):
            b.collections=[next(v for v in a.collections if '/   '+name in v)]
        c=b.collections[0];sc.collection.children.link(c)
        c.name=number+'   /   '+name+' • physical'
        rig=next(o for o in c.all_objects if o.type=='ARMATURE')
        rig.animation_data_clear()
        rig.name='RIG | '+name
        rig.location=O;rig.rotation_euler=(0.,0.,0.);rig.scale=(scale,)*3
        for k in list(rig.keys()):
            if k in {'Source performance','Contact note'}:del rig[k]
        for o in c.all_objects:
            if o.type=='MESH' and o.data.shape_keys:
                o.data.shape_keys.animation_data_clear()
        for p in rig.pose.bones:
            p.matrix_basis=Matrix.Identity(4);p.rotation_mode='QUATERNION'
        self.collection=c;self.actor=rig
        self.rest=rig.data.bones;self.frames={};self.prev={};self.prev_limb={}
    def start(self):self.frames={}
    def point(self,n):return self.rest[n].head_local*self.scale
    def direction(self,n):return axis(self.rest[n].tail_local-self.rest[n].head_local)
    def length(self,n):return self.rest[n].length*self.scale
    def put(self,n,x,m):
        self.frames[n]=Matrix.Translation(V(x)/self.scale)@m.to_4x4()@Matrix.Translation(-self.rest[n].head_local)
    def origin(self,n):
        p=self.rest[n]
        return self.scale*(self.frames[n if n in self.frames else p.parent.name]@p.head_local)
    def orient(self,n):
        return self.frames[n].to_3x3()
    def point_at(self,n,x,t,roll=0.):
        d=axis(t-x)
        m=rotate(d,roll)@self.direction(n).rotation_difference(d).to_matrix()
        self.put(n,x,m)
    def orient_limb(self,n,x,t,front,roll=0.):
        d=axis(t-x)
        src=frame(self.direction(n),-Y)
        dst=frame(d,front)
        m=rotate(d,roll)@dst@src.transposed()
        if n in self.prev_limb:
            base=self.prev_limb[n]
            m2=rotate(d,180.)@m
            if abs(m2.to_quaternion().dot(base))>abs(m.to_quaternion().dot(base))+.212:m=m2
        self.prev_limb[n]=m.to_quaternion()
        self.put(n,x,m)
    def hand(self,s,p,fingers,dorsal,curl=(.2,.2,.2,.2,.2),spread=0.,twist=0.):
        tag=side(s);n='Hand'+tag
        d=self.direction(n);back=axis((-Y).cross(d))*s
        # The +X axis in the digit chart is dorsal. Fingertips curl inward about its transverse axis.
        R=rotate(fingers,twist)@frame(fingers,dorsal)@frame(d,back).transposed()
        self.put(n,p,R)
        hinge=axis(d.cross(back))
        for j,name in enumerate(['Index','Middle','Ring','Little','Thumb']):
            m=R
            for k in range(3):
                b=name+'.0'+str(k+1)+tag;v=self.origin(b)
                if k==0:
                    amount=spread*((j-1.49)*.31 if j<4 else -1.)
                    m=m@rotate(back,s*amount)
                ang=([51.,74.,48.] if j!=4 else [24.,29.,22.])[k]
                m=m@rotate(hinge,-ang*float(curl[j]))
                self.put(b,v,m)
    def bake(self,f):
        for n,T in self.frames.items():
            bot=self.rest[n];p=self.actor.pose.bones[n]
            if bot.parent:
                rel=self.frames[bot.parent.name].inverted_safe()@T
            else:rel=T
            M=bot.matrix_local.inverted_safe()@rel@bot.matrix_local
            q=M.to_quaternion()
            if n in self.prev and self.prev[n].dot(q)<0:q.negate()
            self.prev[n]=q.copy();p.rotation_quaternion=q;p.location=M.to_translation()
            p.keyframe_insert(data_path='rotation_quaternion',frame=f,group=n)
            if not any(n.startswith(a) for a in ('Thumb','Index','Middle','Ring','Little')):
                p.keyframe_insert(data_path='location',frame=f,group=n)
    def facial(self,cues):
        for o in self.collection.all_objects:
            if o.type!='MESH' or not o.data.shape_keys:continue
            data=o.data.shape_keys
            for k in list(data.key_blocks)[1:]:
                typ=k.name.split()[0]
                if typ not in ('Jaw','Brow','Lids','Gaze'):continue
                j=('Jaw','Brow','Lids','Gaze').index(typ)
                for f,*row in cues:
                    k.value=row[j];k.keyframe_insert(data_path='value',frame=f)
            if data.animation_data and data.animation_data.action:
                data.animation_data.action.name=self.name+' | Acting • '+o.name
    def end(self,tag):
        a=self.actor.animation_data.action;a.name=tag
        for curve in a.fcurves:
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        self.actor['Take']=tag
