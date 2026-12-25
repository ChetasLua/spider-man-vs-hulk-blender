"""Read through every frame of the three new packages; run as Blender 4.5 script."""
from pathlib import Path
import bpy,json,math
D=Path(__file__).resolve().parent
for name,first,last,n in [('Detect',1035,1074,1),('Catch',1151,1167,1),('Recovery',456,519,3)]:
 p=(D if name!='Recovery' else D.parent/'Recovery')/(name+'.blend')
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
 s=bpy.context.scene; r=s.render
 ids=[m.frame for m in s.timeline_markers if m.camera]
 assert len(ids)==n and s.frame_start==first and s.frame_end==last
 assert not bpy.data.libraries and not bpy.data.movieclips and not bpy.data.sounds
 assert not any(x.source in ('MOVIE','SEQUENCE') or (x.source=='FILE' and not x.packed_file) for x in bpy.data.images if x.type=='IMAGE')
 assert not s.sequence_editor or not s.sequence_editor.strips
 assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(3840,2160,100)
 assert r.fps==24 and abs(r.fps_base-1.001)<.0001
 shots=[]
 for f in range(first,last+1):
  s.frame_set(f)
  assert math.isfinite(s.camera.matrix_world.determinant()) and abs(s.camera.matrix_world.determinant()-1.)<.00001
  assert all(not ob.is_missing for ob in s.objects)
  shots.append(dict(frame=f,camera=s.camera.name,lens_mm=round(s.camera.data.lens,5)))
 report={'package':p.name,'timeline':ids,'first':first,'last':last,'version':bpy.app.version_string,'engine':r.engine,'dimensions':[r.resolution_x,r.resolution_y],'scene_objects':len(s.objects),'mesh_polygons':sum(len(m.polygons) for m in bpy.data.meshes),'cameras':shots}
 (D/'proof'/(name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1))
 print('COMPLETE',name,len(shots),len(s.objects),report['mesh_polygons'],flush=True)
