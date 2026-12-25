"""Create the portable S01 assembly without copying or modifying the character or room files."""
import sys,bpy
from pathlib import Path
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
sys.path.insert(0,str(SRC))
from look import look,window
from link_into_standoff import ROOM
WITNESS='08   /   Witness cameras'
ACTORS=('01   /   Spider-Man','02   /   Hulk')
WORLD='P03   •   Blue steel bounce'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='S01   |   Standoff in the penthouse'
look(s);s.render.filepath='//Frames/S01_';s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=16;s.render.use_persistent_data=True
s.render.use_motion_blur=False;s.render.motion_blur_shutter=.39
def load(path,names,world=False):
 path=path.resolve()
 if not path.exists():raise FileNotFoundError(path)
 with bpy.data.libraries.load(str(path),link=True,relative=False) as (src,dst):
  assert all(name in src.collections for name in names),[name for name in names if name not in src.collections]
  dst.collections=list(names)
  if world:
   assert WORLD in src.worlds
   dst.worlds=[WORLD]
 for c in dst.collections:s.collection.children.link(c)
 if world:s.world=dst.worlds[0]
load(ROOT.parent/'Standoff'/'Standoff.blend',ACTORS)
load(ROOT/'Window.blend',(ROOM,WITNESS),True)
s.camera=s.objects['W • Matched aperture']
for f,n in [(1,'Recover'),(15,'Hands open'),(40,'Brace'),(54,'Look left'),(85,'Standoff'),(97,'Advance'),(119,'Pivot'),(131,'Cut')]:
 s.timeline_markers.new(n,frame=f)
s.frame_set(85);bpy.context.view_layer.update()
for ob in s.objects:
 if ob.type in ('ARMATURE','CAMERA','LIGHT'):ob.hide_set(True)
for lib in bpy.data.libraries:
 print('LIBRARY',lib.filepath)
 lib.filepath=bpy.path.relpath(lib.filepath,start=str(ROOT))
 assert lib.filepath.startswith('//')
 print('RELATIVE',lib.filepath)
window()
s['Timing']='Source frames 1–131 at 24000/1001. Hero 85. 3840×1608 active gate.'
s['Performance']='Parented FK cast and keyed aperture. Independent three-key wind deformation on the linen strips.'
s['Set']='To adjust lights, props or wind, edit Window.blend. To adjust the performance, edit ../Standoff/Standoff.blend. Save and reload the assembly.'
note=ROOT/'NOTES.md'
if note.exists():bpy.data.texts.new('00   •   Window / shot assembly').write(note.read_text())
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Assembly.blend'),compress=True,relative_remap=False)
print('ASSEMBLY',s.name,len(s.objects),'objects, camera',s.camera.name)
