"""Engraved chest badge, receiver clamps and perforation fabric on the independent eyepieces."""
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import bpy,math,numpy as np
from math import sin,cos,pi
def material(label):
 return next(m for m in bpy.data.materials if m.name.startswith('S  /  ') and label in m.name)
def mesh(name,col,rig,verts,faces,materials,tags=None):
 me=bpy.data.meshes.new('S  /  '+name);me.from_pydata(verts,[],faces);me.update()
 for m in materials:me.materials.append(m)
 if tags is not None:me.polygons.foreach_set('material_index',np.asarray(tags,np.int32))
 me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
 coords=me.attributes.new('sculpt_coords','FLOAT_VECTOR','POINT')
 coords.data.foreach_set('vector',np.asarray(verts,'float32').ravel())
 o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.parent=rig
 mod=o.modifiers.new('Skin   /   fitted to anatomy','ARMATURE')
 mod.object=rig;mod.use_deform_preserve_volume=True
 return o
def crest(actor,rig):
 # Replace the earlier wide-angle emblem with a flatter field of long, angled blades.
 for o in list(actor.all_objects):
  if 'Crest • chest' in o.name:bpy.data.objects.remove(o,do_unlink=True)
 skin=next(o for o in actor.all_objects if 'Seamless athletic form' in o.name);d=skin.data
 shell=BVHTree.FromPolygons([v.co for v in d.vertices],[p.vertices[:] for p in d.polygons])
 verts=[];faces=[];binding=[]
 z0=1.3862
 def push(x,z,raise_):
  x*=.821;z=z0+.788*(z-z0)
  pt,n,k,_=shell.ray_cast(Vector((x,-.321,z)),Vector((0.,1.,0.)),.411)
  assert pt is not None,(x,z)
  p=d.polygons[k];weights={};total=.0
  for i in p.vertices:
   q=d.vertices[i];r=1./max(.00022,(q.co-pt).length_squared**.5)
   for g in q.groups:
    name=skin.vertex_groups[g.group].name;v=r*g.weight
    weights[name]=weights.get(name,.0)+v;total+=v
  binding.append({nm:w/total for nm,w in weights.items()})
  verts.append((pt+n*raise_)[:])
  return len(verts)-1
 def outsole(path,width,heights):
  count=len(path);n=8;rows=[]
  for j,(x,z) in enumerate(path):
   dx,dz=path[min(count-1,j+1)]-path[max(j-1,0)]
   m=width[j]/max(1.e-7,np.hypot(dx,dz));a=[]
   for k in range(n):
    t=pi*2*k/n
    i=push(x-m*dz*cos(t),z0+z+m*dx*cos(t),heights[0]+heights[1]*sin(t))
    a.append(i)
   rows.append(a)
  for i in range(count-1):
   for j in range(n):
    k=(j+1)%n
    faces.append([rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j]])
  faces.extend([rows[0][::-1],rows[-1]])
 def segments(guide,side):
  p=np.asarray(guide,float)*[side,1.,1.]
  pts=np.vstack([np.linspace(x,y,max(3,round(np.linalg.norm(y[:2]-x[:2])/.00251)),endpoint=False) for x,y in zip(p,p[1:])]+[p[-1:]])
  return pts[:,:2],pts[:,2]
 for side in [-1,1]:
  for stroke in [
   [(.004,.003,.0032),(.039,.022,.0032),(.073,.036,.0038),(.076,.039,.0040),(.061,.089,.0034),(.041,.115,.00047)],
   [(.005,.002,.0029),(.042,.034,.0037),(.039,.058,.0031),(.027,.072,.00043)],
   [(.005,.0,.0025),(.043,-.017,.0031),(.051,-.024,.0032),(.046,-.073,.0030),(.033,-.118,.00033)],
   [(.006,-.002,.0032),(.081,-.027,.0041),(.085,-.031,.0042),(.071,-.085,.0037),(.052,-.147,.00025)]]:
   path,width=segments(stroke,side);outsole(path,width,(.00246,.00101))
 z=np.linspace(-.038,.014,35)
 w=np.interp(z,[-.038,-.033,-.018,-.011,-.005,.0,.006,.012,.014],[.00048,.0086,.012,.011,.0084,.0091,.0088,.0057,.0021])
 outsole(np.column_stack([z*0.,z]),w,(.003,.00161))
 obj=mesh('Emblem • sternum inlay',actor,rig,verts,faces,[material('Anthracite')])
 groups={}
 for i,weights in enumerate(binding):
  for k,v in weights.items():
   if k not in groups:groups[k]=obj.vertex_groups.new(name=k)
   groups[k].add([i],v,'REPLACE')
 obj['Fabrication']='Nine contoured solids, bonded to the rest-surface weights under the pectoral panels.'
def clasp(actor,rig):
 # Side-facing cartridge rails are visible at the reverse close angle, outside the gloved palm.
 key='Forearm.L';bone=rig.data.bones[key]
 p=bone.head_local.copy();axis=(bone.tail_local-p).normalized()
 y=Vector((0.,1.,0.));x=y.cross(axis).normalized()
 verts=[];faces=[];tags=[]
 def point(x0,y0,z0):return (p+x*x0+y*y0+axis*z0)[:]
 def tube(q,radius,d,length,id,scale=1.,bits=12):
  base=len(verts)
  taps=[(-1.,.57),(-.98,.78),(-.911,1.),(.91,1.),(.975,.78),(1.,.54)]
  for u,w in taps:
   for j in range(bits):
    a=2*pi*j/bits
    verts.append(point(q[0]+w*radius*cos(a),q[1]+scale*w*radius*sin(a),d+u*length))
  for j in range(bits):
   for h in range(len(taps)-1):
    a=base+h*bits+j;b=base+h*bits+(j+1)%bits
    faces.append((a,b,b+bits,a+bits));tags.append(id)
  faces.append(list(range(base,base+bits))[::-1]);tags.append(id)
  faces.append(list(range(base+(len(taps)-1)*bits,base+len(taps)*bits)));tags.append(id)
 tube((.031,0.),.008,.216,.046,0,2.34)
 for k in [-1,1]:
  tube((.034,.0093*k),.00776,.215,.041,1)
  for w in (.193,.234):tube((.034,.0093*k),.00794,w,.0033,0)
 obj=mesh('Wrist • outboard trigger and clamps',actor,rig,verts,faces,[material('rolled gasket'),material('Titanium')],tags)
 obj.vertex_groups.new(name=key).add(list(range(len(verts))),1.,'REPLACE')
def diffusion(m):
 n=96;a=np.arange(n)/n-.5;u,v=np.meshgrid(a,a)
 t=((u*2.36)**2+(v*2.84)**2)**.5
 z=np.clip((t-.47)/.31,0.,1.);z=.13+.81*z*z*(3.-2*z)
 tile=bpy.data.images.new('OPTICS   /   Biaxial microperforation',width=n,height=n,alpha=False,float_buffer=False)
 tile.colorspace_settings.name='Non-Color';tile.pixels.foreach_set(np.stack([z,z,z,np.ones_like(z)],axis=-1).astype('float32').ravel())
 tile.update();tile.pack()
 nt=m.node_tree;link=nt.links.new
 def node(kind,caption,x,y):
  n=nt.nodes.new('ShaderNode'+kind);n.label=caption;n.location=(x,y);return n
 bs=nt.nodes.get('Principled BSDF')
 uv=node('Attribute','Mould coordinates',-1530,-514);uv.attribute_name='sculpt_coords'
 turn=node('VectorRotate','Tilted optical mesh',-1278,-514);turn.rotation_type='EULER_XYZ'
 turn.inputs['Rotation'].default_value=(pi*.5,.044,.43)
 xyz=node('VectorMath','0.92 mm centres',-992,-536);xyz.operation='SCALE';xyz.inputs['Scale'].default_value=1087.
 tex=node('TexImage','Circular perforations',-723,-648);tex.image=tile;tex.interpolation='Linear';tex.extension='REPEAT'
 tint=node('ValToRGB','Smoked diffuser',-407,-566)
 tint.color_ramp.elements[0].color=(.044,.113,.131,1.);tint.color_ramp.elements[1].color=(.493,.695,.754,1.)
 bump=node('Bump','Recessed holes',-390,-900)
 bump.inputs['Strength'].default_value=.158;bump.inputs['Distance'].default_value=.000081
 for src,dst in [(uv.outputs['Vector'],turn.inputs['Vector']),(turn.outputs[0],xyz.inputs[0]),(xyz.outputs[0],tex.inputs[0]),
                 (tex.outputs[0],tint.inputs[0]),(tint.outputs[0],bs.inputs['Base Color']),
                 (tex.outputs[0],bump.inputs['Height']),(bump.outputs[0],bs.inputs['Normal'])]:link(src,dst)
def tailor(actor,rig):
 crest(actor,rig);clasp(actor,rig)

