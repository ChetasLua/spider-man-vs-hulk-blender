"""cc_wipe.py: shot 11 - Spider-Man passed through the lens at 619-620, so the frame went black. Slide him to camera right for those frames."""
import bpy
from mathutils import Vector
OFF={618:(0,0),618.4:(0,0),618.6:(.27,-.04),619:(.27,-.04),620:(.33,-.08),620.4:(.33,-.08),620.6:(0,0),621:(0,0)}   # steps fall between shutters, so the blur never crosses the lens
def apply(s,c):
    b=next(o for o in s.objects if o.name.startswith('S  /  Seamless athletic form'));roots=[]
    r=b
    while r.parent:r=r.parent
    arm=[m.object for m in b.modifiers if m.type=='ARMATURE' and m.object]
    for q in arm:
        while q.parent:q=q.parent
        roots.append(q)
    if r not in roots:roots.append(r)
    if any(q!=r for q in arm) and r is b:roots=[q for q in roots if q is not b] if arm else roots
    for f,(x,z) in OFF.items():
        s.frame_set(int(f),subframe=f-int(f));M=s.camera.matrix_world.to_3x3();d=M@Vector((x,0,z))
        for q in roots:q.delta_location=d;q.keyframe_insert('delta_location',frame=f)
    for q in roots:
        a=q.animation_data.action
        fc=[k for k in (a.fcurves if hasattr(a,'fcurves') else []) if k.data_path=='delta_location']
        for k in fc:
            for p in k.keyframe_points:p.interpolation='LINEAR'
    return {'roots':[q.name for q in roots],'children':len([o for o in s.objects if o.parent in roots]),'others':[o.name for o in s.objects if o.name.startswith('S') and not o.parent and o not in roots][:12]}
