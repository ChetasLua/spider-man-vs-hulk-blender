"""Final pan, pressured glove and physically reflected, re-posed Giant bust.
Only the two modeling collections from the sibling sculpt are appended. No external library survives."""
from stage import *
from anatomy import cowl,grip
from finish import Material,node,link,rgb
from fracture import make
def load_bust(st,mat):
 source=ROOT.parent/'Giant'/'Giant.blend'
 with bpy.data.libraries.load(str(source),link=False) as (src,dst):
  dst.collections=[c for c in src.collections if 'Relightable mesh instances' in c or 'RIG   •   tracked base' in c]
 assert len(dst.collections)==2
 parts=[]
 for collection in dst.collections:
  st.s.collection.children.link(collection)
  parts.extend(collection.all_objects)
  if 'Relightable' in collection.name:collection.name='69   •   40   /   Giant • 48 relightable parts'
  else:collection.name='69   •   41   /   Giant • pose controls'
 st.s.frame_set(3295);bpy.context.view_layer.update()
 bag=set();blocks=[];controls={}
 for ob in parts:
  ob.animation_data_clear()
  if ob.type=='EMPTY':controls[ob.name[:2]]=ob
  if ob.type!='MESH':continue
  if ob.data.shape_keys:
   kb=ob.data.shape_keys;kb.animation_data_clear()
   if kb not in blocks:blocks.append(kb)
  for slot in ob.material_slots:
   m=slot.material;slot.link='DATA';slot.material=m
   if m in bag:continue
   mat.wrap(m,'B_Giant',mirror=True);bag.add(m)
 # The reflected left shoulder falls away towards the parapet, unlike the straighter
 # front-facing portrait. Preserve the original control cage and give the drop a slider.
 for ob in parts:
  if ob.type!='MESH' or not ('Pectoral' in ob.name or 'Frayed shoulder' in ob.name):continue
  if not ob.data.shape_keys:ob.shape_key_add(name='Portrait stance',from_mix=False)
  k=ob.shape_key_add(name='Reflected shoulder • release',from_mix=False)
  p=np.empty(len(k.data)*3,np.float32);k.data.foreach_get('co',p);p=p.reshape(-1,3)
  w=np.clip((p[:,0]+.144)/1.84,0.,1.)
  p[:,2]-=.103+.729*w*w*(3.-2.*w)
  k.data.foreach_set('co',p.ravel());k.value=1.
 print('Giant | appended meshes',sum(o.type=='MESH' for o in parts),'materials',len(bag),'key blocks',len(blocks),flush=True)
 carrier=empty('69   /   Reflected actor • damped motion',st.helper,st.stage)
 trim=empty('69   CTRL   |   Reflected giant',st.control,carrier,style='CIRCLE',size=.162)
 trim['Purpose']='This is the actual actor, behind the taking camera. Move it and its reflection moves.'
 for ob in parts:
  if ob.parent is None:ob.parent=trim
 # A full optical reflection looking back at a volumetric actor, not a texture placed on the pane.
 carrier.rotation_mode='QUATERNION'
 face=controls['01'];jaw=controls['03'];roof=controls['04']
 for f,v in zip(frames(69),TRACK['return_pose']):
  x,y,scale,roll,pitch,emotion=map(float,v)
  loc=st.pos((x,y,-3882.))
  carrier.location=loc
  carrier.scale=V((112.,109.,99.8))*(st.unit*scale)
  carrier.rotation_quaternion=Quaternion((0.,1.,0.),roll)@Quaternion((0.,0.,1.),math.pi)
  for path in ('location','rotation_quaternion','scale'):key(carrier,path,f,'Reflection • translation and roll')
  face.rotation_euler=(math.radians(-pitch),0.,math.radians((.51-emotion)*4.32))
  key(face,'rotation_euler',f,'Turn away')
  # Synchronise brow, opening, suspended jaw and accompanying groom deformations.
  blink=.08+.22*emotion+.45*math.exp(-((f-3434.)/3.26)**2)
  values={'Lids | screen left':min(1.,blink),'Lids | screen right':min(1.,blink*1.06),
          'Lips | seal':.934-.615*emotion,'Chin | lead':.16+.41*emotion,'Brow | glabella':.24+.62*emotion}
  for shape in blocks:
   for k in shape.key_blocks[1:]:
    if k.name in values:k.value=values[k.name];key(k,'value',f)
  jaw.location=(0.,.012*emotion,.021-.03*emotion);roof.location=(0.,.003*emotion,.009-.015*emotion)
  key(jaw,'location',f);key(roof,'location',f)
 st.s.frame_set(st.hero)
 return parts
def light_return(st):
 q=st.pos((352.,434.,-143.));h=st.pos((594.,136.,-3882.))
 for name,d,energy,size,color in [
   ('Cloud wash',(-.306,-.51,.229),3.62,.422,(.702,.858,1.)),
   ('Cool reveal',(.364,-.22,.38),2.65,.338,(.88,.97,1.)),
   ('Warm rim',(.281,.064,-.28),.915,.29,(.61,.763,.85))]:
  st.lamp(name,q+V(d),q,color,energy,size)
 for name,d,energy,size,color in [
   ('Face • cold side',(-.262,.39,.24),2.81,.316,(.771,.901,1.)),
   ('Face • soft frontal',(.11,.53,-.076),.759,.447,(.914,.936,1.)),
   ('Face • rim',(.191,-.141,.284),2.51,.254,(.65,.766,1.)),
   ('Exterior spill',(-.38,.126,-.12),.632,.318,(.512,.773,.861))]:
  st.lamp(name,h+V(d),h,color,energy,size)
def physical_return(st):
 # Independent material instances share the actual mesh data and animation. They permit
 # a genuine optical focus pull with no captured illumination or pre-existing depth blur.
 cut=bpy.data.scenes.new('82   |   Focus pull • physical lighting')
 setup_scene(cut,69);cut.name='82   |   Focus pull • physical lighting'
 cut.world=st.s.world;cut.view_settings.view_transform='AgX'
 cut.view_settings.look='AgX - Medium High Contrast';cut.view_settings.exposure=-.16
 cut.cycles.samples=18;cut.cycles.use_denoising=True;cut.cycles.use_light_tree=True
 cut.render.filepath='//Frames/Rack_'
 c=bpy.data.collections.new('82   •   Physical surface instances');cut.collection.children.link(c)
 refs=bpy.data.collections.new('82   •   Linked performance');cut.collection.children.link(refs)
 local={}
 for ob in list(st.s.objects):
  if ob.type=='MESH':
   new=ob.copy();new.name='P   |   '+ob.name;c.objects.link(new)
   if 'Hanging splinter' in ob.name:
    hinge=st.pos((444.,67.,891.))
    new.matrix_basis=Matrix.Translation(hinge)@Matrix.Rotation(.029,4,'Z')@Matrix.Rotation(-.011,4,'X')@Matrix.Translation(-hinge)
   for j,slot in enumerate(new.material_slots):
    src=slot.material
    if src not in local:
     m=src.copy();m.name='P   |   '+src.name
     nt=m.node_tree
     for group in list(nt.nodes):
      if group.type=='GROUP' and group.label=='Actor-specific color':
       if not group.inputs[0].links:continue
       source=group.inputs[0].links[0].from_socket
       for edge in list(group.outputs[0].links):nt.links.new(source,edge.to_socket)
       nt.nodes.remove(group)
     if 'true ray mirror' in src.name:
      # Only the workshop study adds dusty silver and tips one loose hanging fragment.
      # The calibrated pane stays optically flat to keep the sensor fit non-destructive.
      coat=nt.nodes.get('Planar silver • real reflection')
      coat.inputs['Roughness'].default_value=.008
      uv=node(nt,'ShaderNodeTexCoord','Silver coordinates',-1178,133)
      grit=node(nt,'ShaderNodeTexNoise','Traffic film',-917,133)
      grit.inputs['Scale'].default_value=13.74;grit.inputs['Detail'].default_value=5.
      grit.inputs['Roughness'].default_value=.77
      link(nt,uv,'Object',grit,'Vector')
      range_=node(nt,'ShaderNodeValToRGB','Patina',-531,48)
      range_.color_ramp.elements[0].color=rgb('acc2c5');range_.color_ramp.elements[0].position=.336
      range_.color_ramp.elements[1].color=rgb('f1ffff');range_.color_ramp.elements[1].position=.651
      link(nt,grit,0,range_,0);link(nt,range_,0,coat,0)
     if 'Cracked edge' in src.name:
      bs=nt.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=rgb('96c4ce')
      bs.inputs['Emission Strength'].default_value=.586;bs.inputs['Metallic'].default_value=.627
     local[src]=m
    slot.link='OBJECT';slot.material=local[src]
  elif ob.type!='CAMERA':refs.objects.link(ob)
 cam=st.camera.copy();cam.data=st.camera.data.copy();cam.name='82   A   |   Focus pull'
 if cam.data.animation_data and cam.data.animation_data.action:cam.data.animation_data.action=cam.data.animation_data.action.copy()
 refs.objects.link(cam);cut.camera=cam;data=cam.data
 data.dof.use_dof=True;data.dof.aperture_fstop=30.8;data.dof.aperture_blades=9
 for f,depth in [(3348,2328.),(3380,2334.),(3399,2401.),(3408,2705.),(3414,3184.),(3418,4311.),(3423,7643.),(3428,8234.),(3453,8223.)]:
  data.dof.focus_distance=st.unit*depth;data.dof.keyframe_insert(data_path='focus_distance',frame=f)
 data['Focus marks']='Near pressure pad → slab edge → image distance behind silver. Orthographic perspective surrogate.'
 return cut
def rear(s):
 st=Stage(69,s);mat=Material(st);mat.cowl();mat.grip();mat.mirror()
 actor=st.actor();cowl(st,mat,actor);grip(st,mat,actor)
 make(st,mat)
 load_bust(st,mat);light_return(st)
 target=st.pos((594.,136.,-3810.))
 actor_cam=st.camera3d('69   C   |   Actual bust behind camera',target+V((-.267,.545,.065)),target,57.)
 a=st.pos((164.,581.,-20.))
 inspection=st.camera3d('69   B   |   The grip • overview',a+V((.324,-.573,.146)),a,48.)
 st.s.frame_set(3429);bpy.context.view_layer.update()
 physical_return(st)
 return st
