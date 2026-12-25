"""Subframe FK retargeting. Contact and planted soles stay locked through the shutter.
Kinematic chain solves are baked into ordinary native FK keys, never script handlers.
No integer-frame pose is moved.
"""
from pathlib import Path
import json,bpy,sys
from math import sqrt
from mathutils import Matrix,Vector,Quaternion
BASE=Path(__file__).resolve().parents[1]
FIN=2701;START=2667
def gx_matrix(t,timing):
    i=min(int(t)-START,len(timing)-2);u=t-START-i
    row=timing[i];after=timing[i+1]
    q=Matrix(row['matrix']).to_quaternion().slerp(Matrix(after['matrix']).to_quaternion(),u)
    point=Vector(row['contact']).lerp(Vector(after['contact']),u)
    return Matrix.Translation(point)@q.to_matrix().to_4x4()@Matrix.Translation(Vector((-.248,0.,0.)))
def bone_matrix(q,p):
    m=q.to_matrix().to_4x4();m.translation=p
    return m
class Chain:
    def __init__(self,rig,interval,tip,rate,timing):
        self.r=rig;self.a=rig.animation_data.action
        self.interval=interval;self.tip=tip;self.rate=rate;self.timing=timing
        if tip.startswith('Hand'):self.triple=['UpperArm.R','Forearm.R','Hand.R'];self.arm=True
        else:
            side=tip[-2:];self.triple=['Thigh'+side,'Shin'+side,'Foot'+side];self.arm=False
        self.names=[];b=self.r.pose.bones[self.tip]
        while b:self.names.insert(0,b.name);b=b.parent
        self.channels={};self.rel={};self.rest={};self.rows={}
        self.get_curves()
        self.scale=self.r.scale.x
        self.world=Matrix.Diagonal((self.scale,self.scale,self.scale,1.))
        self.inverse=self.world.inverted()
        self.goal=self.fk(self.interval)[self.tip]
        self.mount=gx_matrix(self.interval,self.timing).inverted()@self.world@self.goal
        self.extensions=[]
    def get_curves(self):
        parent=None
        for name in self.names:
            pb=self.r.pose.bones[name]
            self.rest[name]=self.r.data.bones[name].matrix_local.copy()
            self.rel[name]=self.rest[parent].inverted()@self.rest[name] if parent else self.rest[name]
            parent=name
            for key,n in [('location',3),('rotation_quaternion',4)]:
                path=pb.path_from_id(key);curves=[]
                for j in range(n):
                    fc=self.a.fcurves.find(path,index=j)
                    curves.append(fc)
                self.channels[name,key]=curves
    def read(self,b,k,t):
        return [fc.evaluate(t) if fc else float(k=='rotation_quaternion' and i==0)
                for i,fc in enumerate(self.channels[b,k])]
    def fk(self,t):
        M=Matrix.Identity(4);out={}
        for name in self.names:
            q=Quaternion(self.read(name,'rotation_quaternion',t));q.normalize()
            v=Vector(self.read(name,'location',t))
            M=M@self.rel[name]@bone_matrix(q,v);out[name]=M
        return out
    def align(self,old,axis,pt):
        q=old.to_quaternion()
        d=(q@Vector((0,1,0))).rotation_difference(axis.normalized())
        return bone_matrix(d@q,pt)
    def solve(self,t):
        M=self.fk(t)
        a,b,c=self.triple
        if self.arm:goal=self.inverse@gx_matrix(t,self.timing)@self.mount
        else:goal=self.goal
        p=M[a].translation;w=goal.translation
        n=(w-p).normalized();length=(w-p).length
        x=self.r.data.bones[a].length;y=self.r.data.bones[b].length
        # If the linear target crosses the edge of reach, reserve a tiny
        # amount of bend and distribute the difference at the shoulder/hip.
        extra=max(0.,length-x-y+.00013)
        self.extensions.append((extra*self.scale*1000,t))
        p+=n*extra;length-=extra
        mid=(x*x-y*y+length*length)/(2*length)
        h=sqrt(max(0.,x*x-mid*mid))
        pole=M[b].translation-p;pole-=pole.dot(n)*n
        if pole.length<1.e-7:pole=n.orthogonal()
        e=p+n*mid+pole.normalized()*h
        M[a]=self.align(M[a],e-p,p)
        M[b]=self.align(M[b],w-e,e)
        M[c]=goal
        for k in self.triple:
            par=self.r.pose.bones[k].parent.name
            basis=self.rel[k].inverted()@M[par].inverted()@M[k]
            q=basis.to_quaternion()
            if q.dot(Quaternion(self.read(k,'rotation_quaternion',t)))<0:q.negate()
            self.rows.setdefault((k,'rotation_quaternion'),{})[t]=tuple(q)
            self.rows.setdefault((k,'location'),{})[t]=tuple(basis.translation)
    def prepare(self):
        for f in range(self.interval,FIN):
            rate=self.rate
            for j in range(1,rate):self.solve(f+j/rate)
        print('SUBFRAME',self.r.name,self.tip,'max extension mm, frame',max(self.extensions),flush=True)
    def bake(self):
        for (b,k),values in self.rows.items():
            for j,fc in enumerate(self.channels[b,k]):
                if k=='location' and max(abs(v[j]) for v in values.values())<.000015:continue
                if not fc:
                    path=self.r.pose.bones[b].path_from_id(k)
                    fc=self.a.fcurves.new(path,index=j,action_group=b)
                    for f in range(START,FIN+1):
                        fc.keyframe_points.insert(f,float(k=='rotation_quaternion' and j==0),options={'FAST'})
                for t,v in values.items():fc.keyframe_points.insert(t,v[j],options={'FAST'})
                for point in fc.keyframe_points:point.interpolation='LINEAR'
                fc.update()
def apply(rigs,timing):
    chains=[Chain(rigs[0],2667,'Hand.R',16,timing),Chain(rigs[1],2676,'Hand.R',16,timing),
            Chain(rigs[1],2667,'Foot.R',8,timing),Chain(rigs[1],2667,'Foot.L',8,timing),
            Chain(rigs[0],2695,'Foot.L',8,timing)]
    for c in chains:c.prepare()
    for c in chains:c.bake()
    for r in rigs:r['Shutter']='FK corrections: right arm 16 samples/frame, planted legs 8 samples/frame'
    bpy.context.scene.frame_set(2687);bpy.context.view_layer.update()
if __name__=='__main__':
    s=bpy.context.scene
    p=json.loads((BASE/'sources/timing.json').read_text())
    rigs=[bpy.data.objects['RIG • '+a['label']] for a in p['actors']]
    apply(rigs,p['gx'])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'scratch'/'tested.blend'),compress=True)
