"""Regency. Two physical stages, active-camera switches, one body and one wrist instrument."""
from pathlib import Path
import sys,bpy,json
SRC=Path(__file__).resolve().parent;ROOT=SRC.parent
sys.path[:0]=[str(SRC),str(ROOT.parent/'Unit')]
import dress as d,lobby,destruction as fx
from finish import *
from city import light,wind
from mathutils import Vector,Matrix,Euler,Quaternion
from math import pi,cos,sin
import numpy as np
CAM={r['frame']:r for r in json.loads((SRC/'stage.json').read_text())['cameras']}
def natural(s):
 bg=s.world.node_tree.nodes.get('Background')
 bg.inputs[0].default_value=(.233,.348,.464,1.);bg.inputs[1].default_value=.039
 s.cycles.volume_step_rate=3.82;s.cycles.volume_max_steps=148;s.cycles.volume_bounces=0
 s.render.threads_mode='FIXED';s.render.threads=4
 s.render.film_transparent=False
 s.cycles.sample_clamp_indirect=3.31
def lighting(c):
 sky=(.542,.744,1.);warm=(1.,.411,.139);pale=(.723,.851,.992)
 light(c,'Regency   /   honey sconce','POINT',(0,-.319,1.744),35.62,warm,.106)
 light(c,'Regency   /   floor pool','AREA',(-.201,-1.373,2.253),9.7,warm,(1.7,.648),(0,-.167,.59))
 light(c,'Regency   /   lift ambience','AREA',(-.021,-2.852,1.927),1.9,(1.,.68,.389),(2.36,1.14),(0,-.132,.92))
 light(c,'Regency   /   desk practical','POINT',(2.411,-4.622,1.55),5.42,(1.,.56,.239),.166)
 light(c,'Regency   /   through landing','AREA',(-.297,-7.54,2.458),91.,(.591,.862,1.),(2.134,1.978),(-.356,-5.574,.154))
 light(c,'Regency   /   south glint','AREA',(-2.891,-6.479,.722),57.,(.643,.897,1.),(1.032,2.131),(.46,-4.7,.223))
 light(c,'Regency   /   brass counter','AREA',(3.435,-6.231,2.57),44.2,(.701,.83,.937),(2.472,.561),(.627,-5.241,.249))
 light(c,'Regency   /   lift shaft','AREA',(-1.044,.735,1.754),21.,(.641,.821,.859),(.702,.395),(-1.11,-.2,.358))
 lamp=light(c,'Regency   /   arc trip','POINT',(-.754,.593,1.541),11.,(.365,.718,1.),.108)
 for f,v in [(925,.01),(928,24.),(929,24.),(930,12.),(931,20.),(933,6.),(942,9.),(948,15.),(949,32.),(950,6.),(975,4.)]:
  lamp.data.energy=v;lamp.data.keyframe_insert('energy',frame=f)
 glint=light(c,'Regency   /   lights out','POINT',(.344,-2.943,1.923),3.91,sky,.181)
 for f,v in [(925,.1),(932,2.5),(937,8.),(942,2.44),(963,.36)]:
  glint.data.energy=v;glint.data.keyframe_insert('energy',frame=f)
def grit(c,k,near=False):
 if not near:
  rubble(c,k,'Scree   /   lobby ballast',582,(-3.53,3.42),(-8.176,-.096),.106,.0011,.021,exclude=lambda x,y:abs(x+.511)<1.341 and y>-7.6)
  rubble(c,k,'Wet front   /   glass chips',2415,(-2.168,2.591),(-8.863,-3.671),.063,.001,.003,glass=True,grain=2.33)
  rubble(c,k,'Wet front   /   timber',832,(-2.319,2.278),(-8.327,-2.819),.105,.001,.003,mat=[k.rose,k.walnut,k.sand,k.black,k.iron],grain=2.31)
  rubble(c,k,'Fines   /   marble dust',4850,(-2.34,2.362),(-8.783,-3.502),.029,.001,.003,grain=2.81)
 else:
  rubble(c,k,'Scree   /   broken stair',353,(-2.981,2.35),(-.946,1.55),.069,.003,.028,exclude=lambda x,y:-1.62<x<1.193 and y<.46)
  rubble(c,k,'Wet stair   /   plate glass',1514,(-1.917,1.951),(-.976,1.402),.045,.001,.004,glass=True,grain=1.61,exclude=lambda x,y:abs(y)<.33 and abs(x)<.94)
  rubble(c,k,'Wet stair   /   mortar',3278,(-1.851,1.726),(-1.134,1.384),.027,.001,.002,grain=2.41)
def baton(c,k,p,q):
 a=Vector(p);v=Vector(q)-a
 b=Batch('Impact   /   broken actuator',c)
 b.pole(a,a+v,.021,.017,k.iron,18)
 b.pole(a,a+.483*v,.029,.026,k.black,18)
 for j in range(7):
  t=.036+j*.055;b.pole(a+t*v,a+(t+.027)*v,.031,.031,k.steel,16)
 b.pole(a+.81*v,a+.942*v,.021,.024,k.copper,14)
 b.pole(a+.907*v,a+v,.018,.02,k.high,14)
 b.finish()
def stair(c,k):
 lobby.decking(c,k,(-6,7),(-5,6),.687)
 b=Batch('01    /    limestone staircase',c,.0032)
 for j in range(16):
  z=.17*j;y=1.4+.285*j
  b.box((-.092,y+.143,z+.076),(1.879,.287,.163),k.tread)
  b.box((-.092,y+.124,z+.159),(1.919,.327,.027),k.tan)
  b.box((-.092,y-.044,z+.155),(1.94,.016,.011),k.brass)
  b.box((-.092,y-.018,z+.014),(1.9,.024,.027),k.black)
  for l in range(I(3,17)):
   a=U(.009,.119)
   b.chip((U(-1.,.743),U(y+.016,y+.277),z+.172+a*.242),(a,a*.83,a*.67),C(k.grit),(R(),R(),R()),5)
 for side in [-1,1]:
  x=-.092+side*1.07
  b.box((x,2.37,.55),(.174,2.313,1.19),k.teal)
  b.box((x,1.326,.419),(.354,.487,.826),k.black)
  b.box((x,1.326,.822),(.389,.525,.061),k.iron)
  b.rail((x,1.294,.933),(x,5.876,3.583),.078,.085,k.bronze)
  b.rail((x,1.29,.997),(x,5.86,3.647),.048,.065,k.brass)
  for j in range(9):
   v=Vector((x,1.474+.537*j,.913+.318*j))
   b.pole(v,v-Vector((0.,0.,.972)),.013,.017,k.iron,12)
   b.pole(v-.193*Vector((0.,0.,1.)),v-.238*Vector((0.,0.,1.)),.024,.024,k.copper,12)
 b.box((-.043,5.74,2.042),(3.571,.251,4.611),k.dark)
 b.box((-1.083,2.35,1.5),(.146,2.257,3.184),k.teal)
 b.box((-2.171,1.551,1.442),(1.998,.128,3.224),k.walnut)
 b.box((-1.961,1.393,.066),(1.806,.152,.137),k.black)
 b.box((-1.242,1.092,1.213),(.278,.534,2.562),k.black)
 for j in range(14):
  b.box((-1.131-.012*j,.822,1.277),(.009,.026,2.648),C([k.bronze,k.iron,k.walnut]))
 for x in [-1.03,-.981]:
  b.pole((x,1.16,.013),(x,1.16,2.72),.023,.023,k.silver,20)
  for z in [.022,.427,1.63]:b.pole((x,1.16,z),(x,1.16,z+.04),.035,.035,k.copper,16)
 b.box((1.788,1.571,1.317),(.43,.184,2.741),k.iron)
 b.box((1.774,1.431,.036),(.426,.13,.082),k.black)
 b.box((1.752,1.459,.302),(.302,.118,.367),k.patina)
 b.rail((1.136,1.319,1.843),(1.463,1.12,-.021),.039,.063,k.black)
 b.finish()
 sky=glow('Windows   /   cold morning',(.717,.916,.964),4.46)
 glaze(c,'02    /    landing panel', (1.331,1.595,1.328),.469,2.83,k,sky,1,9)
 glaze(c,'03    /    corner lights',(2.457,1.621,1.425),1.039,2.92,k,sky,3,10)
 b=Batch('04    /    railings and fallen fittings',c)
 for i in range(4):
  v=Vector((-1.831,1.177,.072+.064*i));q=Euler((U(-.25,.25),U(-.4,.3),U(-.21,.353))).to_matrix()
  b.box(v,(1.041,.581,.052),k.iron,q)
  for j in range(8):
   b.box(v+q@Vector((U(-.412,.42),U(-.208,.275),.076)),(.087,.174,.076),C([k.black,k.paper,k.steel,k.pale]),q)
 b.rail((-2.377,.723,1.017),(-1.702,.688,.061),.051,.092,k.walnut)
 b.rail((-2.53,.779,.105),(-1.522,.792,.381),.087,.112,k.copper)
 b.box((2.556,1.218,.183),(.412,.28,.367),k.iron)
 b.pole((2.56,1.22,.31),(2.56,1.22,.378),.158,.143,k.silver,24);b.finish()
 for y in [.083,.348,.928]:cable('05    /    slack power', [(-1.912+.19*j,.499+.422*sin(j*.577+y),.022+.03*cos(j*.895+y)**2) for j in range(9)],.011,k.rubber,c)
 grit(c,k,True)
 baton(c,k,(-1.057,.457,.031),(-.7,.893,.026));baton(c,k,(.813,.745,.027),(.917,1.343,.029))
 light(c,'Landing   /   window slash','AREA',(1.49,1.351,1.254),54.,(.624,.821,1.),(1.376,2.011),(.016,-.162,.149))
 light(c,'Landing   /   mullion bounce','AREA',(2.551,1.352,.489),26.,(.731,.926,.941),(.713,.783),(.178,-.981,.0))
 light(c,'Landing   /   high overcast','AREA',(-.861,.895,2.581),64.,(.592,.785,.924),(1.741,1.037),(-.008,.149,.028))
 light(c,'Landing   /   return','AREA',(-.551,-1.71,.856),16.41,(.543,.785,.897),(1.712,.953),(.0,.0,.221))
 light(c,'Landing   /   reception spill','AREA',(-2.544,-.671,1.316),7.35,(1.,.621,.276),(1.231,1.411),(-.709,.342,.143))
 light(c,'Landing   /   screen wash','AREA',(-1.211,-.811,1.862),32.91,(.401,.752,.897),(1.442,1.366),(-.166,.154,.221))
 light(c,'Landing   /   lateral sky','AREA',(-.834,.392,.934),4.4,(.456,.659,.811),(.437,.653),(-.573,.121,.127))
def device(s,parent):
 # The same rig is seen on the deck before the pickup; +X follows its telescoping carriage.
 path=ROOT.parent/'Gauntlet/Gauntlet_Rig.blend'
 with bpy.data.libraries.load(str(path),link=False) as (source,dest):
  dest.collections=['GX | Wrist module']
 asset=dest.collections[0];ctrl=next(o for o in asset.all_objects if o.name.startswith('GX | CONTROL'))
 ctrl.animation_data_clear()
 for k,v in dict(deploy=.0,jaw=.0,grip=.0,panel=.002,charge=.0).items():ctrl[k]=v
 for title,pos,angle,time in [('Left lift',(.151,-7.471,.071),1.04,[(962,975)]),('Landing',(.361,-1.116,.056),2.83,[(976,1034)])]:
  o=obj('GX    /    '+title,None,parent,pos);o.instance_type='COLLECTION';o.instance_collection=asset;o.empty_display_size=.111
  o.rotation_euler=(.21,.031,angle);d.live(o,time)
def optics(s,col,scenes,rows):
 cams=d.optics(s,col,scenes,rows)
 for j,(a,b,title) in scenes.items():
  camera=cams[j].data;camera.dof.use_dof=True;camera.dof.aperture_blades=8
  for f in range(a,b+1):
   p=rows[f];camera.dof.focus_distance=p['focus'];camera.dof.aperture_fstop=p['fstop']
   camera.dof.keyframe_insert('focus_distance',frame=f);camera.dof.keyframe_insert('aperture_fstop',frame=f)
 return cams
def contact(parent):
 g=bpy.data.node_groups.new('Regency • soft deck contact','GeometryNodeTree')
 for io in ['INPUT','OUTPUT']:
  g.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
 def node(name,x,y):
  n=g.nodes.new(name);n.location=(x,y);return n
 start=node('NodeGroupInput',-295,404);last=node('NodeGroupOutput',678,404)
 pos=node('GeometryNodeInputPosition',-423,131)
 sep=node('ShaderNodeSeparateXYZ',-254,134)
 m=node('ShaderNodeMath',-31,-9);m.operation='SMOOTH_MAX';m.inputs[1].default_value=.00051;m.inputs[2].default_value=.024
 p=node('ShaderNodeCombineXYZ',189,156);q=node('GeometryNodeSetPosition',399,404)
 def link(a,j,b,l):g.links.new(a.outputs[j],b.inputs[l])
 link(start,0,q,'Geometry');link(pos,'Position',sep,0)
 for j in range(2):link(sep,j,p,j)
 link(sep,2,m,0);link(m,0,p,2);link(p,0,q,'Position');link(q,0,last,0)
 for o in list(parent.all_objects):
  if o.type=='MESH' and o.matrix_basis.translation.length<.001 and any(md.type=='ARMATURE' for md in o.modifiers):
   o.modifiers.new('Soft deck contact','NODES').node_group=g
def vignette(c,k):
 b=Batch('Regency    /    dropped cornice',c,.003)
 for z,y,h,w,m in [(2.251,-1.411,.211,.267,k.black),(2.137,-1.332,.035,.054,k.bronze),(2.337,-1.546,.023,.017,k.iron),(2.428,-1.517,.165,.229,k.walnut)]:
  b.box((0.,y,z),(6.768,w,h),m)
 for side in [-1,1]:
  for i in range(3):
   b.box((side*(1.934+.029*i),-1.484,1.117),(.039,.412+.041*i,2.417),k.black if i!=1 else k.iron)
 b.finish()
def darken(k):
 for m in (k.idle,k.school):
  node=next(v for v in m.node_tree.nodes if v.type=='BSDF_PRINCIPLED')
  base=node.inputs['Base Color']
  mult=m.node_tree.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1.
  mult.inputs[2].default_value=(.551,.62,.671,1.)
  mult.location=(node.location.x-247,node.location.y+184)
  if base.is_linked:m.node_tree.links.new(base.links[0].from_socket,mult.inputs[1])
  else:mult.inputs[1].default_value=base.default_value
  m.node_tree.links.new(mult.outputs[0],base)
  node.inputs['Metallic'].default_value=.089
def main():
 opt=d.options();s=d.scene('17 + 18   /   Regency',925,1034,-.642,.345)
 natural(s)
 k=Inventory();darken(k);actors=d.folder('01   /   Fall   •   Spider-Man',s.collection);actors.color_tag='COLOR_01'
 if not opt.no_cast:
  rigs=d.actors(s,actors,SRC/'fall.npz',{0:[(925,962),(976,1034)]},(976,))
  rigs[0].scale=(1.075,)*3;rigs[0].hide_set(True);contact(actors)
 props=d.folder('02   /   Floor instrument',s.collection);device(s,props)
 optics(s,d.folder('03   /   Cameras',s.collection),{17:(925,975,'The lift'),18:(976,1034,'Repose')},CAM)
 c=d.location('04   /   Lift chamber',s.collection,[(925,975)])
 lobby.walls(c,k);lobby.decking(c,k,(-6,7),(-17,2),.621,5);lobby.rear(c,k);vignette(c,k)
 before=set(c.objects);lobby.lobby_desk(c,k)
 for o in set(c.objects)-before:o.location.x+=.169;o.location.y-=.34
 before=set(c.objects);lobby.guard(c,k)
 for o in set(c.objects)-before:o.location.x-=.216
 grit(c,k);lighting(c)
 if not opt.no_fx:fx.breakwall(c,k)
 if not opt.no_air:fx.haze(c,k)
 baton(c,k,(-.96,-7.44,.032),(-.561,-7.982,.029));baton(c,k,(.383,-6.782,.031),(.911,-6.773,.041))
 stair(d.location('05   /   Landing',s.collection,[(976,1034)]),k)
 for f,name in [(928,'Breach'),(934,'Pitch'),(942,'Backfall'),(949,'Roll'),(955,'Tuck'),(962,'Out'),(981,'Skid'),(991,'Hand settles'),(1027,'Awareness')]:s.timeline_markers.new(name,frame=f)
 s['Camera aperture']='3840 × 1608 | 24000/1001. Native animation. No footage overlay.'
 d.glowstage(s,.387,.462,2.36)
 if (ROOT/'README.md').exists():bpy.data.texts.new('00    /    Read me').write((ROOT/'README.md').read_text())
 bpy.data.orphans_purge(do_recursive=True)
 opt.name='Regency' if opt.name=='Assembly' else opt.name
 d.publish(s,opt,ROOT/(opt.name+'.blend'),1010,[925,934,946,955,975,976,991,1010,1034])
if __name__=='__main__':main()

