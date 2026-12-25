"""Rest-space taper and shot-specific optical finish; deforms every seam with its substrate."""
import numpy as np,bpy,math
def ease(x,a,b):
 t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t)
def taper(v):
 p=np.array([.197,0.,1.443])
 t1=math.radians(47.);t2=math.radians(36.)
 u=np.array([math.sin(t1),0.,-math.cos(t1)])
 l=np.array([math.sin(t2),0.,-math.cos(t2)])
 elbow=p+u*.305;wrist=elbow+l*.265
 side=np.sign(v[:,0]);q=v.copy();q[:,0]=abs(q[:,0])
 a=np.sum((q-p)*u,axis=-1);b=np.sum((q-elbow)*l,axis=-1)
 s=ease((a-.305+b)*.5,-.043,.038)
 center=(p+a[:,None]*u)*(1.-s)[:,None]+(elbow+b[:,None]*l)*s[:,None]
 d=np.linalg.norm(q-center,axis=1)
 t=a*(1-s)+(b+.305)*s
 # Ease into the clavicle head and taper back to neutral across the glove.
 amt=ease(t,-.022,.107)*(1-ease(t,.498,.624))
 amt*=ease(q[:,0],.159,.256)*(1.-ease(d,.087,.172))
 amt*=np.interp(t,[-.06,.03,.144,.254,.336,.419,.501,.617],[.02,.158,.201,.134,.184,.21,.121,.049])
 amt*=np.where(side<0,.722,1.)
 q+=(center-q)*amt[:,None]
 # Smooth the deltoid where the skin folds against the shoulder after the impact.
 g=np.exp(-((q[:,0]-.205)/.064)**2-((q[:,2]-1.487)/.079)**2)
 q[:,2]-=.0139*g*ease(q[:,2],1.412,1.497)
 q[:,0]-=.0091*g*ease(q[:,0],.137,.242)
 q[:,1]*=(1.-.049*g)
 q[:,0]*=side
 return q
def fit(actor):
 for ob in actor.all_objects:
  if ob.type!='MESH':continue
  me=ob.data;co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co)
  new=taper(co.reshape(-1,3)).astype('float32')
  me.vertices.foreach_set('co',new.ravel())
  attr=me.attributes.get('sculpt_coords')
  if attr:attr.data.foreach_set('vector',new.ravel())
  me.update()
 for m in bpy.data.materials:
  if not m.name.startswith('S  /  '):continue
  if 'Tailored suit' in m.name or 'Crimson' in m.name:
   for n in m.node_tree.nodes:
    if n.type=='TEX_VORONOI':
     n.inputs['Scale'].default_value=201.;n.inputs['Randomness'].default_value=.087
     for link in n.outputs['Distance'].links:
      if link.to_node.type=='VALTORGB':
       e=link.to_node.color_ramp.elements
       e[0].color=(.045,.047,.058,1.);e[0].position=.15;e[1].position=.504
       for out in link.to_node.outputs[0].links:
        if out.to_node.type=='MIX_RGB':out.to_node.inputs[0].default_value=.628
    if n.type=='BUMP':n.inputs['Strength'].default_value=.326;n.inputs['Distance'].default_value=.000846
    if n.type=='BSDF_PRINCIPLED':
     n.inputs['Specular IOR Level'].default_value=.209;n.inputs['Sheen Weight'].default_value=.051
  if 'Carbon •' in m.name or 'Anthracite •' in m.name:
   n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Coat Weight'].default_value=.093
   n.inputs['Roughness'].default_value=.377


def folds(v):
 x,y,z=v.T;u=np.abs(x);q=np.sign(x)
 side=ease(u,.034,.127)*(1.-ease(u,.153,.213))*ease(z,1.016,1.08)*(1.-ease(z,1.313,1.374))
 def bell(t,w):return np.exp(-(t/w)**2)
 d=np.zeros_like(x)
 for j in range(9):
  h=1.036+j*.0321+.0043*np.sin(j*6.52+y*12.64+q)
  slope=.298+y*.44+np.sin(j*23.1+q)*.31
  f=z-h+y*slope
  strength=.00178+np.sin(j*8.46-1.7*q)*.000764
  d+=strength*(bell(f,.0087)-.75*bell(f-.0097,.0057))
 d+=.0027*bell(z-1.258+.272*y,.062)
 d*=side
 # Secondary compressed folds at the shoulder and beneath the movable neck.
 collar=ease(z,1.448,1.491)*(1.-ease(z,1.55,1.592))*(1.-ease(u,.052,.106))
 d+=.00192*collar*np.sin(243.*z+x*27.7+y*66.)*(.61+.38*np.cos(x*52.3))
 n=np.stack([x,y*1.21,np.zeros_like(y)],axis=-1);n/=np.maximum(.00001,np.linalg.norm(n,axis=1)[:,None])
 return n*d[:,None]
def pleats(actor):
 # Seam, trim and suit move in the same rest field so the black piping stays seated.
 for ob in list(actor.objects)+[o for c in actor.children for o in c.objects]:
  if ob.type!='MESH' or ob.data.shape_keys or 'S  /  ' not in ob.name:continue
  d=ob.data;co=np.empty(len(d.vertices)*3,np.float32);d.vertices.foreach_get('co',co)
  v=co.reshape(-1,3);delta=folds(v)
  if np.max(abs(delta))<.00028:continue
  basal=v+.383*delta
  d.vertices.foreach_set('co',basal.astype('float32').ravel())
  ob.shape_key_add(name='Relaxed weave',from_mix=False)
  k=ob.shape_key_add(name='Costal compression',from_mix=False)
  k.data.foreach_set('co',(basal+1.04*delta).astype('float32').ravel())
  for frame,value in [(2806,.28),(2809,.61),(2811,.912),(2816,.53),(2821,.421),(2828,.67),
                      (2849,.55),(2860,.41),(2864,.68),(2870,.21),(2878,.47),(2884,.99),(2889,.65),
                      (2894,.33),(2900,.51),(2906,1.),(2913,.64),(2917,.85),(2918,.78)]:
   k.value=value;k.keyframe_insert(data_path='value',frame=frame)
  k.id_data.animation_data.action.name='Interstitial weave   /   '+ob.name
def grit(actor,rig):
 """Small limestone splinters carried by local skin weights, not background particles."""
 shell=next(o for o in actor.all_objects if 'Seamless athletic form' in o.name)
 d=shell.data;d.update()
 co=np.empty(len(d.vertices)*3,np.float32);d.vertices.foreach_get('co',co);v=co.reshape(-1,3)
 x,y,z=v.T
 pool=np.flatnonzero((y<-.069)&(abs(x)<.112)&(z>1.032)&(z<1.42))
 rng=np.random.default_rng(61051)
 points=[];faces=[];tags=[];bind=[];mats=[]
 for title,col in [('Aggregate',(.089,.093,.084)),('Plaster',(.281,.253,.194)),('Coke',(.023,.032,.031))]:
  m=bpy.data.materials.new('Dust   /   '+title);m.use_nodes=True
  bs=m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].default_value=(*col,1.);bs.inputs['Roughness'].default_value=.873
  m.diffuse_color=(*col,1.);mats.append(m)
 # Avoid covering the badge with the largest chips; keep several very small chips close to it.
 i=0
 while i<59:
  j=int(rng.choice(pool));vertex=d.vertices[j]
  if vertex.normal.y>-.39:continue
  r=float(rng.uniform(.0031,.0101) if i<17 else rng.uniform(.0016,.0043))
  if abs(x[j])<.037 and z[j]>1.25 and r>.006:continue
  P=v[j]+np.asarray(vertex.normal)*r*.281
  w={shell.vertex_groups[g.group].name:g.weight for g in vertex.groups if g.weight>.001}
  n=int(rng.integers(4,8));a=rng.uniform(0.,np.pi)
  color=int(rng.choice([0,1,2],p=[.4,.16,.44]))
  first=len(points);axis=int(rng.integers(1,4))
  for level in range(2):
   for k in range(n):
    t=2.*np.pi*k/n+a
    scale=r*rng.uniform(.63,1.23)*(1. if level==0 else .634)
    points.append(P+[np.cos(t)*scale+level*.13*r,(.174-level*.821+rng.uniform(-.25,.25))*r,
                    np.sin(t)*scale*rng.uniform(.677,1.112)])
    bind.append((w,i,P,axis))
  for k in range(n):
   a0=first+k;b0=first+(k+1)%n
   faces.append([a0,b0,b0+n,a0+n]);tags.append(color)
  faces.extend([list(range(first,first+n))[::-1],list(range(first+n,first+2*n))]);tags.extend([color,color])
  i+=1
 me=bpy.data.meshes.new('S  /  Embedded grit • aggregate')
 me.from_pydata(points,[],faces);me.update()
 for m in mats:me.materials.append(m)
 me.polygons.foreach_set('material_index',np.asarray(tags,np.int32))
 obj=bpy.data.objects.new(me.name,me);actor.objects.link(obj);obj.parent=rig
 groups={}
 for i,(weights,j,p,a) in enumerate(bind):
  for name,w in weights.items():
   if name not in groups:groups[name]=obj.vertex_groups.new(name=name)
   groups[name].add([i],w,'REPLACE')
 md=obj.modifiers.new('Carried by the suit','ARMATURE');md.object=rig;md.use_deform_preserve_volume=True
 for f,hidden in [(2806,True),(2848,True),(2849,False),(2918,False)]:
  obj.hide_render=hidden;obj.hide_viewport=hidden;obj.keyframe_insert(data_path='hide_render',frame=f);obj.keyframe_insert(data_path='hide_viewport',frame=f)
 obj.shape_key_add(name='Static fragment',from_mix=False)
 for group,frame in [(1,2867),(2,2885),(3,2905)]:
  k=obj.shape_key_add(name='Jolt   /   %d'%frame,from_mix=False)
  a=np.asarray(points).copy()
  for i,(w,j,p,g) in enumerate(bind):
   if group!=g:continue
   a[i]+=np.array([.011*np.cos(j*32.971),-.009-.013*np.sin(j*3413.44)**2,.0064*np.cos(j*32.76)])
  k.data.foreach_set('co',a.astype('float32').ravel())
  for f,v0 in [(frame-2,0.),(frame+1,1.),(frame+4,0.)]:
   k.value=v0;k.keyframe_insert(data_path='value',frame=f)

