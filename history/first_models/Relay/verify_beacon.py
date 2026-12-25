"""Read back and exercise the physical pressure beacon without saving changes."""
from pathlib import Path
import bpy,json
root=Path(__file__).resolve().parent/'proof';root.mkdir(exist_ok=True)
sc=bpy.context.scene;data=bpy.data
c=data.collections['BEACON   /   Contact module']
ctl=c.all_objects['BEACON | CONTROL']
parts=[o for o in c.all_objects if o.type=='MESH']
drivers=[]
for o in [*c.all_objects,*data.lights,*[m.node_tree for m in data.materials if m.node_tree]]:
    if o.animation_data:drivers.extend(o.animation_data.drivers)
def read(lev,fail,p):
    ctl['level']=float(lev);ctl['failure']=float(fail);ctl['press']=float(p)
    ctl.update_tag();bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    m=data.materials['Beacon | hot cathode'].node_tree.nodes.get('Principled BSDF')
    v=c.all_objects['Switch | Travel'].evaluated_get(dg).matrix_world.translation
    return [round(m.inputs['Emission Strength'].default_value,5),round(m.inputs['Emission Color'].default_value[1],5),round(v.z*1000,5)]
report={'name':c.name,'version':bpy.app.version_string,'parts':len(parts),'objects':len(c.all_objects),'drivers':len(drivers),
    'vertices':sum(len(o.data.vertices) for o in parts),'states':['cathode energy','green','switch travel in millimetres'],
    'standby':read(0,0,0),'acquired':read(1,0,0),'failed':read(1,1,1)}
assert not data.libraries and not data.movieclips and not data.sounds
assert len(parts)==11 and len(drivers)==11,(len(parts),len(drivers))
assert all(d.is_valid for d in drivers)
assert report['standby'][0]==0. and report['acquired'][0]>8.8
assert report['failed'][1]<.01 and report['failed'][2]<-.85
(root/'beacon.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('PASS',report,flush=True)
read(1,0,0)
sc.render.resolution_percentage=25;sc.cycles.samples=4
sc.render.threads_mode='FIXED';sc.render.threads=2;sc.cycles.device='CPU';sc.render.filepath=str(root/'Beacon.png')
bpy.ops.render.render(write_still=True)
print('PROOF Beacon',flush=True)

