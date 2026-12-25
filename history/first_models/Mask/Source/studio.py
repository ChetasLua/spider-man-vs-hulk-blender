"""Re-lightable companion scenes share all meshes with the calibrated capture."""
import bpy,math,os
from mathutils import Vector
from shading import node,link,rgb
def backdrop(world):
 # No environment image. A soft studio sweep built from view direction and two diffuse gradients.
 nt=world.node_tree
 bg=nt.nodes['Background'];bg.location=(565,0)
 nt.nodes['World Output'].location=(850,0)
 sky=node(nt,'ShaderNodeTexCoord','Studio direction',-930,40)
 dot=node(nt,'ShaderNodeVectorMath','Elevation',-720,40);dot.operation='DOT_PRODUCT'
 dot.inputs[1].default_value=(.025,.034,-1.)
 link(nt,sky,'Normal',dot,0)
 remap=node(nt,'ShaderNodeMapRange','Soft horizon',-500,40)
 remap.inputs[1].default_value=-.24;remap.inputs[2].default_value=.28
 remap.clamp=True;link(nt,dot,'Value',remap,0)
 ramp=node(nt,'ShaderNodeValToRGB','Velvet sweep',-254,40,247)
 r=ramp.color_ramp;r.interpolation='EASE'
 r.elements[0].color=rgb('131B27');r.elements[1].color=rgb('293845')
 r.elements.new(.38).color=rgb('314451');r.elements.new(.65).color=rgb('557084')
 link(nt,remap,0,ramp,0)
 eye=node(nt,'ShaderNodeLightPath','Camera separation',-210,-298)
 mix=node(nt,'ShaderNodeMixRGB','Diffuse surround',170,46)
 mix.inputs[1].default_value=rgb('455566');link(nt,eye,'Is Camera Ray',mix,0);link(nt,ramp,0,mix,2)
 link(nt,mix,0,bg,0);bg.inputs[1].default_value=.76
def finish(scene,cam,offset,lights):
 backdrop(scene.world)
 stage=bpy.data.objects['CTRL  /  stage']
 stage['Sensor']=1.;stage.id_properties_ui('Sensor').update(min=0.,max=1.,description='1: registered actor paint, 0: physically shaded material study')
 finish=bpy.data.node_groups['FINISH  |  Calibration & orbit'].nodes['Reference finish']
 d=finish.outputs[0].driver_add('default_value').driver;d.type='AVERAGE'
 v=d.variables.new();v.name='Sensor';v.type='SINGLE_PROP';v.targets[0].id=stage;v.targets[0].data_path='["Sensor"]'
 C=offset.matrix_world.translation.copy()
 for obj in lights.objects:
  obj.parent=offset
  obj.location-=C
  if obj.name=='Porcelain key':obj.data.energy*=.65
  if obj.name=='Cyan return':obj.data.energy*=.58
  if obj.name=='Overcast rim':
   obj.data.energy*=1.17
   obj.data.color=(.61,.81,1.)
  if obj.name=='Edge strip':
   obj.data.shape='RECTANGLE';obj.data.size=.09;obj.data.size_y=.44
   obj.data.energy*=1.35;obj.data.color=(1.,.68,.59)
 bpy.data.objects['Porcelain key'].data.energy*=1.28
 bpy.data.objects['Cyan return'].data.energy*=1.72
 bpy.data.objects['Overcast rim'].data.energy*=1.23
 bpy.data.objects['Eye card'].data.energy*=.55
 for name,delta,h,w,power,col in [
   ('Vertical softbox',(-.21,-.18,.085),.29,.05,.83,(.78,.87,1.)),
   ('Reflector right',(.255,-.145,.055),.42,.08,.44,(1.,.92,.8)),
 ]:
  light=bpy.data.lights.new(name,'AREA');light.shape='RECTANGLE';light.size=w;light.size_y=h
  light.energy=power;light.color=col
  obj=bpy.data.objects.new(name,light);lights.objects.link(obj);obj.parent=offset;obj.location=Vector(delta)
  obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
  obj.visible_diffuse=False
 def review_camera(obj,yaw,elev,radius,lens):
  obj.parent=offset
  center=Vector((.0,0.,-.026))
  u=math.radians(yaw);v=math.radians(elev)
  obj.location=center+Vector((math.sin(u)*math.cos(v),-math.cos(u)*math.cos(v),math.sin(v)))*radius
  obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
  obj.data.lens=lens
 portrait=bpy.data.objects['B  /  Workshop three-quarter']
 rear=bpy.data.objects['C  /  Back and nape']
 review_camera(portrait,37,5,.835,49.)
 review_camera(rear,150,11,.89,51.)
 study=bpy.data.objects.new('D  /  Form study',portrait.data.copy())
 cam.objects.link(study)
 review_camera(study,-26,7,.827,48.)
 scene.name='A    |    Mask • registered 4K'
 for o,label,path,clay in [(portrait,'B    |    Workshop • material','Studio',False),(study,'C    |    Workshop • clay','Clay',True)]:
  other=scene.copy();other.use_fake_user=True;other.name=label;other.camera=o
  other.render.use_border=False;other.render.film_transparent=False;other.render.dither_intensity=.55
  other.render.resolution_x=1920;other.render.resolution_y=1080;other.render.resolution_percentage=100
  other.render.filepath='//Frames/'+path+'_'
  other.cycles.samples=10;other.cycles.pixel_filter_type='BLACKMAN_HARRIS';other.cycles.use_denoising=True
  if clay:other.view_layers[0].material_override=bpy.data.materials['Study   •   kaolin']
  other.frame_set(1969)
 stage.select_set(True);bpy.context.view_layer.objects.active=stage

