"""Check library-only reuse in an empty file, under --disable-autoexec."""
from pathlib import Path
import sys, bpy, json, math
from mathutils import Vector, Matrix
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import attach
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
socket,c,mod=attach.mount(scene=s)
assert c.parent==socket
assert not any(o.library for o in mod.all_objects) and not mod.library and not len(bpy.data.cameras) and not any(o.source in {'FILE','MOVIE'} for o in bpy.data.images)
assert c.animation_data.action
assert all(o.parent for o in mod.all_objects)
report={'library':'Gauntlet_Rig.blend','asset':mod.name,'rig_objects':len(mod.all_objects),
    'mesh_objects':sum(o.type=='MESH' for o in mod.all_objects),
    'base_vertices':sum(len(o.data.vertices) for o in mod.all_objects if o.type=='MESH'),
    'base_polygons':sum(len(o.data.polygons) for o in mod.all_objects if o.type=='MESH'),
    'bevel_stacks':sum(m.type=='BEVEL' for o in mod.all_objects for m in o.modifiers),
    'pressure_axis_constraints':sum(m.type=='DAMPED_TRACK' for o in mod.all_objects for m in o.constraints),
    'states':[]}
get=lambda n:next(o for o in mod.all_objects if o.name.startswith(n))
carriage=get('GX • Deployment carriage');jaw=get('GX • Upper jaw')
brake=get('GX • Dorsal brake')
corona=get('GX • corona 1')
arcs=get('50 | Emitter • branching arc')
assert len(arcs.data.shape_keys.key_blocks)==4
for f in [1075,1105,1147,1155,1165,1912,2289,2604,2687,2798,2801,2809]:
    s.frame_set(f);bpy.context.view_layer.update()
    state={prop:float(c[prop]) for prop in ['deploy','grip','jaw','charge','panel']}
    assert all(-1e-5<=q<=1.00001 for q in state.values()),(f,state)
    assert abs(carriage.location.x-.094*state['deploy'])<3e-6
    assert abs(jaw.rotation_euler.y+1.17*state['jaw'])<3e-6
    assert abs(brake.rotation_euler.y+.37*state['grip'])<3e-6
    assert abs(corona.data.energy-4.4*state['charge']**2.6)<3e-5
    assert bool(arcs.hide_render)==(state['charge']<.012)
    report['states'].append(dict(frame=f,**{k:round(v,4) for k,v in state.items()},
        travel_mm=round(carriage.location.x*1000,2),upper_jaw_deg=round(math.degrees(jaw.rotation_euler.y),2),
        light_W=round(corona.data.energy,3),arcs_visible=not arcs.hide_render))
    print('GX',f,report['states'][-1])
drivers=[]
for obj in [*bpy.data.objects,*bpy.data.lights,*[q.node_tree for q in bpy.data.materials if q.node_tree]]:
    if obj.animation_data:
        for fc in obj.animation_data.drivers:
            drivers.append(fc)
            assert fc.driver.is_valid and fc.driver.is_simple_expression,(obj,fc.data_path,fc.driver.expression)
report['simple_drivers']=len(drivers)
attach.release_action(c)
c['deploy']=.5;c['grip']=.43;c['jaw']=.2;c['charge']=.35
c.update_tag();bpy.context.view_layer.update()
assert abs(carriage.location.x-.047)<3e-6
assert abs(jaw.rotation_euler.y+.234)<3e-6
socket.location=(.3,-.7,.44);socket.rotation_euler.z=math.pi*.5
bpy.context.view_layer.update()
assert (carriage.matrix_world.translation-Vector((.3,-.653,.44))).length<2e-5
report['manual_controls']='pass'
report['parent_space']='pass'
# Reopen in a clean scene and exercise linked and appended mounting on an actual companion hand.
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
comp=here.parent/'Standoff'/'Standoff.blend'
if comp.exists():
    with bpy.data.libraries.load(str(comp),link=False) as (src,dst):
        dst.collections=[next(x for x in src.collections if x.endswith('/   Spider-Man'))]
    actor=dst.collections[0];s.collection.children.link(actor)
    arm=next(o for o in actor.all_objects if o.type=='ARMATURE')
    for link,side in [(False,'R'),(True,'L')]:
        obj,c,module=attach.standoff(arm,side,scene=s,link=link)
        assert (c is None)==link and bool(module.library)==link
        errors=[];dots=[]
        for f in [1,43,61,97,116]:
            s.frame_set(f);bpy.context.view_layer.update()
            b=arm.pose.bones['Hand.'+side]
            errors.append((arm.matrix_world@b.head-obj.matrix_world.translation).length)
            direction=arm.matrix_world.to_3x3()@(b.tail-b.head)
            dots.append(direction.normalized().dot((obj.matrix_world.to_3x3()@Vector((1,0,0))).normalized()))
        assert max(errors)<.00002 and min(dots)>.99998,(side,errors,dots)
        report['mount '+side]={'link':link,'max_error_mm':round(max(errors)*1000.,6),'min_finger_alignment':round(min(dots),6)}
(here/'proof').mkdir(exist_ok=True)
(here/'proof'/'rig.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('VERIFIED MOUNT',report.get('mount R'),report.get('mount L'),report['simple_drivers'],'drivers',report['mesh_objects'],'meshes')

