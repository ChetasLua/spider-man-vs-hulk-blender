"""Place model origins at their fittings and group multipart props into editable movement pivots."""
from kit import *

def pivots(root):
 bpy.context.view_layer.update()
 meshes=[o for o in root.all_objects if o.type=='MESH' and o.display_type!='WIRE']
 for ob in meshes:
  center=sum((V(p) for p in ob.bound_box),V((0,0,0)))/8
  ob.data.transform(Matrix.Translation(-center),shape_keys=True)
  ob.location+=center
  ob.data.update()
 bpy.context.view_layer.update()
 def group(label,starts,origin=None,floor=False):
  parts=[o for o in root.all_objects if o.name.startswith(starts) and o.parent is None]
  if not parts:return
  if origin is None:
   corners=[o.matrix_world@V(p) for o in parts if o.type=='MESH' for p in o.bound_box]
   low=V([min(p[i] for p in corners) for i in range(3)])
   high=V([max(p[i] for p in corners) for i in range(3)])
   origin=(low+high)*.5
   if floor:origin.z=0.
  loc=V(origin)
  g=object_('P03   /   '+label,None,parts[0].users_collection[0])
  g.empty_display_size=.113;g.empty_display_type='CIRCLE';g.location=loc
  for part in parts:
   old=part.matrix_world.copy()
   part.parent=g
   part.matrix_parent_inverse=Matrix.Identity(4)
   part.matrix_basis=Matrix.Translation(-loc)@old
  g['Assembly']='Pivot for %d linked pieces; change this transform to move the prop.'%len(parts)
  return g
 for i in range(11):group('Chair %02d'%(i+1),('C2%02d '%i,'C3%02d '%i),floor=True)
 group('Signals console',('E01 ','E02 ','E03 ','E04 ','E05 ','P03 • Scope'),floor=True)
 group('Cinema tripod',('C09 ','C10 '),floor=True)
 group('Desk suite',('C02 ','C03 ','C04 ','C05 ','P03 • Desk practical'),floor=True)
 group('Vitrine and glass',('C06 ','C08 ','D11 '),floor=True)
 group('Broken partition',tuple('D0%d '%j for j in range(1,7)),floor=True)
 group('Collapsed section',('D07 ','D08 '),floor=True)
 group('Sill console',('C01 ','D09 '),floor=True)
 group('Porcelain lamp',('F07 ','F08 ','F09 ','P03 • Tipped lamp'),origin=(2.279,1.578,.716))
 group('Projector and beam',('F03 ','F04 ','F05 ','F06 ','F12 ','F13 ','P03 • Projector'),origin=ray(488.,95.8,9.49))
 for j,x in enumerate((368.8,614.1)):
  prefix='F0%d'%(1+j)
  group('Sconce %02d'%(j+1),(prefix+' ','P03 • '+prefix+' '),origin=ray(x,225,DEPTH-.132))
 root['Purpose']='S01 / window standoff. 1 BU = 1 m. +Y into scene. Root = world origin.'
 root['Aperture']='Use the animated W camera, or F • Source aperture in Standoff; 3840 × 1608, 24000/1001 fps.'
 root['Practical relight']='The practical emission and dust volumes are geometry, not compositor treatments.'
 bpy.context.view_layer.update()
