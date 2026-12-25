from pathlib import Path
import bpy,sys,numpy as np
sys.path.insert(0,str(Path('code').resolve()))
from types import SimpleNamespace
import anatomy_hulk as H, titan,solace
from mathutils import Vector
for t,a,fr in [('Snarl',3132,[3136,3143,3165,3184]),('Resolve',3269,[3272,3294,3315,3345])]:
    bpy.ops.wm.open_mainfile(filepath=str(Path('studio/Stages',t+'.blend').resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    ctx={'take':t,'start':a,'end':3187 if a==3132 else 3347}
    print(solace.apply(s,ctx))
    things={k:[o for o in H._objects(s) if titan._identity(o)==('bust',k)] for k in ['portrait','pupil','iris','tear','white','lashes']}
    head=things['portrait'][0]
    print('TAGS',[(k,len(q),q[0].name,q[0].parent.name) for k,q in things.items() if len(q)>0])
    print('KEYS',[(f.data_path,round(f.evaluate(fr[1]),2)) for f in head.data.shape_keys.animation_data.action.fcurves if 'Lid' in f.data_path])
    for f in fr:
        s.frame_set(f);bpy.context.view_layer.update()
        eye=head.matrix_world.inverted()@s.camera.matrix_world.translation
        dg=bpy.context.evaluated_depsgraph_get()
        skin=head.evaluated_get(dg)
        for o in things['pupil']:
            ev=o.evaluated_get(dg)
            wm=head.matrix_world.inverted()@ev.matrix_world
            mid=sum((wm@v.co for v in ev.data.vertices),Vector((0.,0.,0.)))/len(ev.data.vertices)
            hit,loc,nrm,idx=skin.ray_cast(eye,(mid-eye).normalized())
            def coords(v):return np.round([466+250*v.x,155-250*v.z,195-250*v.y],1).tolist()
            print('EYE',t,f,o.name,coords(mid),'hit',coords(loc),'occlusion',round(((mid-eye).length-(loc-eye).length)*250,1),idx)
            if idx>=0:print('HIT',coords(head.data.vertices[skin.data.polygons[idx].vertices[0]].co))
            if f==fr[0]:
                for z in ['white','iris','tear','pupil']:
                    for u in things[z]:
                        if u.parent==o.parent:print(z,u.name,u.location[:],u.scale[:])
