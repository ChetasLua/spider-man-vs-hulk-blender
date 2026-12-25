"""62 • Hammer. Late backlight pickup. Reuses the Pressure rig and camera,
adds real lit air and skyline contrast behind the existing stage."""
import sys,bpy,os,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from mathutils import Vector
case=dict(CASES['Pressure'],start=2919,end=2954,take='Hammer',clips=['Hammer'],project='studio/Remaster/Pressure.blend')
src=Path(case['project']);s=openfile(src);s.frame_set(2933);bpy.context.view_layer.update()
assert s['Take ID']=='Pressure'
s.name='62   /   Hammer • Storm window'
s.frame_end=2954;s.frame_start=2919
for mark in list(s.timeline_markers):
    if mark.frame>2954:s.timeline_markers.remove(mark)
# Float the new lighting card outside the west opening, behind the shoulder.
def area(label,p,at,power,size,col):
    d=bpy.data.lights.new(label,'AREA');o=bpy.data.objects.new(label,d)
    s.collection.objects.link(o);o.location=p
    o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    d.energy=power;d.color=col;d.shape='RECTANGLE';d.size,d.size_y=size;d.spread=math.radians(92)
keys={}
for o in list(s.objects):
    if o.type!='LIGHT':continue
    if 'west sun' in o.name:gain=3.88
    elif 'Back ' in o.name:gain=.56
    elif 'hair edge' in o.name or 'Dust return' in o.name:gain=.51
    elif 'aperture' in o.name:gain=.43
    else:gain=.049
    old=o.data.energy
    # This is the exterior camera only; the neighboring interior light cues are not needed.
    if o.data.animation_data:o.data.animation_data_clear()
    o.data.energy=old*gain
    keys[o.name]=[round(old,3),round(o.data.energy,3)]
area('West / knife through smoke',(-2.33,-.63,3.72),(-.33,.05,1.46),528.,(1.46,.78),(.88,.962,1.0))
area('West / left rim',(-1.86,-2.34,1.76),(-.11,-.08,1.16),93.,(.76,1.61),(.75,.884,1.))
# Back plate consists of modeled buildings. Make the facades read through haze.
rng=random.Random(3173)
affected=set()
for o in list(s.objects):
    if o.type!='MESH' or not o.name.startswith(('The island','West side')) or 'clearing' in o.name:continue
    for m in o.data.materials:
        if not m or m in affected or not m.use_nodes:continue
        affected.add(m)
        nt=m.node_tree
        for n in list(nt.nodes):
            if n.type not in {'EMISSION','BSDF_PRINCIPLED'}:continue
            pt=n.inputs.get('Color') if n.type=='EMISSION' else n.inputs.get('Base Color')
            if not pt:continue
            color=nt.nodes.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY';color.inputs[0].default_value=.93
            color.location=(n.location.x-194,n.location.y-140);color.label='Window reflection variation'
            if pt.is_linked:nt.links.new(pt.links[0].from_socket,color.inputs[1])
            else:color.inputs[1].default_value=pt.default_value
            a=rng.uniform(.487,1.156);color.inputs[2].default_value=(min(1.28,a*.961),a,min(1.23,a*1.034),1)
            nt.links.new(color.outputs[0],pt)
    if o.name.startswith('West side'):o.location.z+=rng.uniform(-.36,.77)
if s.world and s.world.use_nodes:
    nt=s.world.node_tree
    for n in nt.nodes:
        if n.type!='BACKGROUND':continue
        sock=n.inputs['Strength']
        if sock.is_linked:continue
        if nt.animation_data and nt.animation_data.action:
            for c in nt.animation_data.action.fcurves:
                if c.data_path==sock.path_from_id('default_value'):c.mute=True
        sock.default_value=.023
for o in s.objects:
    if o.type=='MESH' and o.name.startswith(('H  /  ','S  /  ','R2 · S','H2 · ')):
        o.visible_glossy=True
s.render.use_motion_blur=True
s['Pickup']='62 / Rebalanced silhouette, brighter west edge and skyline relief'
rep=dict(context=case,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),changes={'direction':'Rear-lit with subdued practicals and warm rim','lights':keys,'materials':len(affected)})
file=Path('studio/Remaster/Hammer.blend')
publish(s,case,file)
scene=openfile(file);rep['reopen']=audit(scene);rep['bytes']=file.stat().st_size;rep['sha256']=hashlib.sha256(file.read_bytes()).hexdigest();rep['file']=str(file)
atomic('critique/Build/Hammer.json',rep);atomic('critique/Cues/Hammer.json',rep['changes'])
print('PICKUP_OK',rep['bytes'],rep['changes']['materials'],flush=True)
lampconfig(scene,9,5,25,False)
meter(scene,case,[2933],Path('critique/Approval')/'Hammer',False)
print('PICKUP_VIEWED',flush=True)
