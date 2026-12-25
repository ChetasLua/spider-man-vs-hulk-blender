"""Native Blender 4.5 environment. Run blender -t 3 -b --factory-startup -P Source/build.py.
The only build-time input besides the authored modules is the numeric Standoff camera track."""
import sys,os,json
from pathlib import Path
SRC=Path(__file__).resolve().parent
ROOT=SRC.parent
sys.path.insert(0,str(SRC))
from kit import *
import room,window_wall,practicals
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='Window   |   S01 penthouse'
from look import look,window
look(s)
world=bpy.data.worlds.new('P03   •   Blue steel bounce')
world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.115,.145,.21,1.)
world.node_tree.nodes['Background'].inputs[1].default_value=.27;s.world=world
root=collection('03   /   Penthouse',None,5)
cams=collection('08   /   Witness cameras',None,4)
def camera(name,where,target,lens):
 c=bpy.data.cameras.new(name);o=object_(name,c,cams);o.location=where;aim(o,target);c.lens=lens;c.sensor_width=36.;c.sensor_fit='HORIZONTAL'
 c.clip_start=.02;c.clip_end=140.;c.display_size=.18;c.passepartout_alpha=1.
 return o
cam=camera('W • Matched aperture',(0,Y0,Z0),(0,0,Z0),32)
cam.rotation_mode='QUATERNION';base=cam.rotation_quaternion.copy()
for r in json.loads((SRC/'track.json').read_text()):
 i=r['frame'];cam.rotation_quaternion=base@Quaternion((0,0,1),r['angle'])
 cam.keyframe_insert('rotation_quaternion',frame=i)
 cam.data.lens=r['lens_mm']*r['scale'];cam.data.shift_x=-r['x']/960;cam.data.shift_y=r['y']/960
 for prop in ('lens','shift_x','shift_y'):cam.data.keyframe_insert(prop,frame=i)
s.camera=cam
camera('X • Window return',(-5.43,-.95,1.446),(2.41,1.173,1.599),23.5)
camera('Y • Elevated survey',(-4.05,-4.88,3.42),(-.58,1.12,1.21),30)
camera('Z • Practical',(1.50,-.835,1.334),(2.276,1.384,.678),48)
for label,time in [('Wind',1),('Standoff',85),('Cross',131)]:s.timeline_markers.new(label,frame=time)
palette();room.build(root);window_wall.build(root);practicals.build(root)
import furnishings,damage,station
furnishings.build(root);damage.build(root);station.build(root)
from assemblies import pivots
pivots(root)
s.frame_set(85)
window()
note=ROOT/'NOTES.md'
if note.exists():bpy.data.texts.new('00   •   Window / notes').write(note.read_text())
bpy.context.preferences.filepaths.save_version=0
target=ROOT/'Window.blend' if '--draft' not in sys.argv else ROOT/'scratch'/'Set.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
print('Set:',len(root.all_objects),'objects',sum(len(o.data.polygons) for o in root.all_objects if o.type=='MESH'),'base polygons')
if '--proof' in sys.argv:
 exec(compile((SRC/'proof.py').read_text(),str(SRC/'proof.py'),'exec'),{'__file__':str(SRC/'proof.py')})

