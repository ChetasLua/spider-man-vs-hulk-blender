"""Area-light rig. Offset, extent, calibrated trial power, illuminant and glossy-only mask."""
from pathlib import Path
import bpy,json
from physical_sky import obj
SRC=Path(__file__).resolve().parent
LIGHTS=[
 ('Window • left',(-.40,.25,.10),.18,.50,1.31,(.79,.901,1.),False),
 ('Window • right',(.40,.275,.05),.2,.47,1.31,(1.,.96,.884),False),
 ('Overhead',(.0,.124,.446),.683,.361,1.3,(.825,.903,1.),False),
 ('Direct left',(-.44,-.021,.045),.15,.39,.68,(.772,.912,1.),False),
 ('Direct right',(.44,-.021,.045),.15,.39,.68,(1.,.947,.863),False),
 ('Tempered left',(-.331,-.184,.15),.35,.337,.53,(.71,.822,1.),False),
 ('Tempered right',(.331,-.184,.15),.35,.337,.53,(.718,.856,1.),False),
 ('Overcast',(.024,-.189,.421),.383,.362,.465,(.756,.877,1.),False),
 ('Frontal return',(.0,-.376,.09),.468,.641,.177,(.754,.842,.964),False),
 ('Left edge',(-.184,.301,.051),.129,.327,1.319,(.772,.916,1.),False),
 ('Right edge',(.182,.342,.051),.173,.413,1.31,(1.,.932,.839),False),
 ('Card left',(-.341,-.192,.067),.185,.29,.161,(.752,.895,1.),True),
 ('Card right',(.334,-.175,.082),.199,.288,.168,(1.,.952,.88),True),
 ('Top strip',(-.049,-.194,.263),.344,.116,.221,(.694,.827,1.),True),
 ('Raking softbox',(.229,-.043,.311),.313,.123,.681,(.717,.869,1.),False),
 ('Horizon',(-.309,-.016,-.28),.197,.28,.094,(.716,.894,1.),False),
 ('Diffuser return',(.066,-.35,.121),.064,.153,.074,(.91,.986,1.),True),
 ('Crown backlight',(-.068,.266,.214),.513,.176,1.563,(.832,.919,1.),False)]
def install(calibration=False):
 s=bpy.context.scene;stage=bpy.data.collections['07   |   Storm light']
 for o in list(stage.objects):bpy.data.objects.remove(o,do_unlink=True)
 centre=bpy.data.objects['Shot  /  dolly'];factors=None
 if not calibration and (SRC/'flux.json').exists():factors=json.loads((SRC/'flux.json').read_text())
 s.world.node_tree.nodes['Background'].inputs[1].default_value=.0125
 for i,(name,delta,width,h,power,color,spec) in enumerate(LIGHTS):
  if factors and max(factors[name])<.005:continue
  lamp=bpy.data.lights.new(name,'AREA');lamp.energy=power;lamp.size=width;lamp.size_y=h;lamp.color=color;lamp.shape='RECTANGLE'
  o=obj(stage,'Storm   /   '+name,lamp);o.parent=centre;o.location=delta
  o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler();o.hide_set(True)
  if spec:o.visible_diffuse=False
  if calibration:
   group=s.view_layers[0].lightgroups.add(name='A%02d'%i);o.lightgroup=group.name
  elif factors:
   for frame,q in zip(factors['frames'],factors[name]):
    lamp.energy=power*q;lamp.keyframe_insert(data_path='energy',frame=frame)
   for cv in lamp.animation_data.action.fcurves:
    for pt in cv.keyframe_points:
     pt.handle_left_type='AUTO_CLAMPED';pt.handle_right_type='AUTO_CLAMPED'

