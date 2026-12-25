"""Import once per mount. No installer, script handlers or Python expressions beyond Blender simple drivers."""
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
from math import radians
ROOT=Path(__file__).resolve().parent
LIBRARY=ROOT/'Gauntlet_Rig.blend'
ASSET='GX | Wrist module'
CONTROL='GX | CONTROL'

def mount(scene=None,parent=None,*,link=False,path=LIBRARY):
    """Return (wrist_axis_empty, editable_controller_or_None, module_collection).
    Parent supplies wrist origin, forward +X and dorsal +Z. Link keeps animation in the library.
    """
    if scene is None:scene=bpy.context.scene
    target=bpy.data.collections.new('GX | Wrist mount')
    scene.collection.children.link(target)
    with bpy.data.libraries.load(str(Path(path).resolve()),link=link) as (src,dst):
        if ASSET not in src.collections:raise RuntimeError('Missing '+ASSET)
        dst.collections=[ASSET]
    module=dst.collections[0]
    socket=bpy.data.objects.new('GX | WRIST AXES',None)
    target.objects.link(socket);socket.empty_display_type='ARROWS';socket.empty_display_size=.143
    socket.parent=parent
    if link:
        socket.instance_type='COLLECTION';socket.instance_collection=module
        controller=None
    else:
        target.children.link(module)
        controller=next(o for o in module.all_objects if o.name.startswith(CONTROL))
        controller.parent=socket
    return socket,controller,module

def standoff(armature,side='R',scene=None,*,link=False,roll_degrees=0.,path=LIBRARY):
    """Mount to the wrist/head of Hand.R on this project's metric Standoff armature.
    The relative basis uses that actor's edit-pose finger and dorsal directions, not a world-up guess.
    """
    if side not in ('R','L'):raise ValueError('side is R or L')
    if scene is None:scene=bpy.context.scene
    bone_name='Hand.'+side
    bone=armature.data.bones[bone_name]
    socket,controller,module=mount(scene,link=link,path=path)
    guide=bpy.data.objects.new('GX | Socket • '+bone_name,None)
    socket.users_collection[0].objects.link(guide)
    guide.empty_display_size=.044
    c=guide.constraints.new('COPY_TRANSFORMS')
    c.target=armature;c.subtarget=bone_name;c.head_tail=0.
    axis=(bone.tail_local-bone.head_local).normalized()
    dorsal=Vector((0.,-1.,0.)).cross(axis).normalized()*(-1. if side=='R' else 1.)
    target=Matrix((axis,dorsal.cross(axis),dorsal)).transposed()
    basis=bone.matrix_local.to_3x3().inverted_safe()@target
    socket.parent=guide
    socket.rotation_mode='QUATERNION'
    socket.rotation_quaternion=(basis@Matrix.Rotation(radians(roll_degrees),3,'X')).to_quaternion()
    return socket,controller,module

def release_action(controller):
    """Unassign, not delete, the control take for hand-keying. Drivers and arc shape keys remain."""
    if controller is None:raise RuntimeError('Append the editable module with link=False')
    if controller.animation_data and controller.animation_data.action:
        old=controller.animation_data.action
        old.use_fake_user=True
        controller.animation_data.action=None
        return old

