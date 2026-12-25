"""Rebuild the two source-timed macro shots and their physical inspection scenes in Blender 4.5 LTS."""
import sys,bpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from anatomy import *
from finish import Material
from stage import studio
def lights67(st):
 p=V((.0,-.076,.003))
 for title,d,power,size,rgb in [
  ('Cloud',(.126,-.238,.17),1.06,.163,(.79,.881,1.)),
  ('Flag edge',(-.147,-.193,.092),.554,.126,(.83,.89,1.)),
  ('Cape return',(-.151,-.14,-.098),.45,.123,(1.,.628,.437)),
  ('Back light',(.194,.193,.148),1.82,.196,(.66,.84,1.))]:
  st.lamp(title,p+V(d),p,rgb,power,size)
 st.lamp('Glint',p+V((.12,-.17,.072)),p,(.873,.968,1.),.213,.052,.009)
def first(s):
 st=Stage(67,s);mat=Material(st);parent=st.actor()
 socket(st,parent);mat.cowl();mat.globe();mat.grip()
 head=cowl(st,mat,parent);globe(st,mat,head);grip(st,mat,parent)
 lights67(st)
 target=st.pos((520.,178.,-507.))
 cam=st.camera3d('67   B   |   Form • three-quarter',(.303,-.543,.107),(.0,-.009,-.005),55.)
 eye=st.camera3d('67   C   |   Exposed iris',(.066,-.253,.009),target,107.)
 sf=studio(s,cam,'80   |   Cowl • physical lighting')
 cut=studio(s,eye,'81   |   Section • iris behind the mesh')
 for studio_scene in (sf,cut):
  for c in studio_scene.view_layers[0].layer_collection.children:
   if 'The grip' in c.name or (studio_scene==cut and 'Diffusers' in c.name):c.exclude=True
 return st
def second(s):
 from return_scene import rear
 return rear(s)
def run():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 ua=first(bpy.context.scene);built=[ua]
 if '--only-eye' not in sys.argv:
  s=bpy.data.scenes.new('Return');bpy.context.window.scene=s
  built.append(second(s))
 for st in built:
  bpy.context.window.scene=st.s;st.s.frame_set(st.hero);bpy.context.view_layer.update()
  for o in list(st.helper.objects)+list(st.cameras.objects)+list(st.lights.objects):
   if o!=st.sensor:o.hide_set(True)
  st.stage.hide_set(False)
  print('SHOT',st.shot,'objects',len(st.s.objects),'raw polygons',sum(len(o.data.polygons) for o in st.s.objects if o.type=='MESH'))
 for sc in bpy.data.scenes:
  f=3217 if sc.name[:2] in ['67','80','81'] else 3429
  sc.frame_set(f)
 bpy.context.window.scene=ua.s;ua.s.frame_set(3217);bpy.context.view_layer.update()
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type!='VIEW_3D':continue
   sp=area.spaces.active;sp.overlay.show_overlays=False;sp.show_gizmo=False
   sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=12
   sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
   sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD';sp.clip_start=.0005;sp.clip_end=15.
 draft='--draft' in sys.argv or '--only-eye' in sys.argv
 path=ROOT/'scratch'/'Study.blend' if draft else ROOT/'Reflection.blend'
 path.parent.mkdir(exist_ok=True,parents=True)
 for im in bpy.data.images:
  if im.source=='SEQUENCE':
   k=im.name.split('   |')[0]
   im.filepath=bpy.path.relpath(str(texpath(k)),start=str(path.parent))
  elif im.source=='FILE' and not im.packed_file:im.pack()
 note=ROOT/'NOTES.md'
 if note.is_file():bpy.data.texts.new('00 | Reflection • read first').write(note.read_text())
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
 print('Published',path)
run()
