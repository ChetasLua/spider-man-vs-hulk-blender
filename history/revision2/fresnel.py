"""Finishing unit / three physical insert stages.
New shoulder silhouette, hand posts and follow-through on the last swing;
controlled rim and highlight break-up on knuckle, glass, sweater and mask.
"""
import bpy
from mathutils import Quaternion
from math import sin,pi,radians
from movement import V,X,Y,Z,R,Camera,Tracks,find_cast,unit,rail,ease,beat,suf
from lighting import area

def chipped(m,large):
    nt=m.node_tree;bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs:return False
    tc=nt.nodes.new('ShaderNodeTexCoord');tc.location=(-1600,1020)
    def noise(scale,y):
        q=nt.nodes.new('ShaderNodeTexNoise');q.location=(-1330,y);q.inputs['Scale'].default_value=scale
        q.inputs['Detail'].default_value=5.57;q.inputs['Roughness'].default_value=.69
        nt.links.new(tc.outputs['Object'],q.inputs['Vector']);return q.outputs['Fac']
    fleck=noise(61. if large else 124.,1192)
    n=nt.nodes.new('ShaderNodeValToRGB');n.label='Uneven dry patches';n.location=(-1080,1207)
    a,b=n.color_ramp.elements;a.position=.35;b.position=.694
    a.color=(.183,.224,.317,1.);b.color=(1.19,1.16,1.,1.)
    nt.links.new(fleck,n.inputs[0])
    s=bs.inputs['Base Color']
    blend=nt.nodes.new('ShaderNodeMixRGB');blend.location=(-738,1160)
    blend.blend_type='MULTIPLY';blend.inputs[0].default_value=.734
    if s.is_linked:nt.links.new(s.links[0].from_socket,blend.inputs[1])
    else:blend.inputs[1].default_value=s.default_value
    nt.links.new(n.outputs['Color'],blend.inputs[2]);nt.links.new(blend.outputs[0],s)
    micro=noise(247. if large else 414.,934)
    b=nt.nodes.new('ShaderNodeBump');b.label='Offset reflected plane';b.location=(-791,917)
    b.inputs['Strength'].default_value=.38;b.inputs['Distance'].default_value=.0017 if large else .00075
    nt.links.new(micro,b.inputs['Height'])
    if bs.inputs['Normal'].is_linked:nt.links.new(bs.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
    nt.links.new(b.outputs[0],bs.inputs['Normal'])
    for k,p in [('Specular IOR Level',.187),('Coat Weight',.037),('Coat Roughness',.41)]:
        if k in bs.inputs and not bs.inputs[k].is_linked:bs.inputs[k].default_value=p
    return True

def cut38(s,bank,r):
    cast=find_cast(s,bank,r);o=s.camera
    for f in range(1895,1924):
        c=Camera(o,bank(o),bank(o.data),f)
        spider=cast[0].pose(f);h=cast[1].pose(f)
        # A faster arrival, deceleration of the hip and a short delayed snap of the neck.
        p=ease(f,1895,1902);load=ease(f,1899,1904)
        drop=beat(f,1899,1905,1906,1913)
        roll=beat(f,1900,1904,1907,1913)
        tx,ty,handx,handy=rail(f,[(1895,8.,3.,138,62),(1898,122.,0.,139,37),(1900,91.,4.,156,43),
             (1903,56.,9.,177,92),(1906,30.,2.,163,88),(1911,2.,-2.,137,92),(1917,-5.,-10.,124,107),(1923,-6.,-8.,113,109)])
        q=c.q
        boots={sd:(spider.at('Foot'+suf(sd)),spider.at('Shin'+suf(sd)),spider.rot('Foot'+suf(sd))) for sd in (-1,1)}
        neck=spider.skull();offset=c.back(2*tx,2*ty,max(1.6,c.uv(neck).z)) if c.uv(neck) else V(0,0,0)
        delta=q@Quaternion(Z,radians(-9.6*roll+6.*load))@q.inverted()
        spider.body(None,spider.rot('Pelvis'),delta@spider.rot('Chest')@R(40.*load,1.16,-7.3),delta@spider.rot('Head')@R(36.*load,-15.,-5.))
        spider.move(offset+(neck-spider.skull())*.685)
        hip=spider.at('Pelvis')
        for sd,(end,knee,foot) in boots.items():
            k=suf(sd)
            spider.ik(sd,True,end,knee+q@V(.174,.105*sd,.099),.86*load,rebuild=True)
            spider.rotate('Foot'+k,foot,load)
        pt=spider.at('Hand.R');pos=c.uv(pt)
        if pos:
            n=spider.at('UpperArm.R')
            wrist=pt+c.back(2*handx-pos.x,2*handy-pos.y,pos.z)+q@V(0.,0.,.034)
            spider.ik(-1,False,wrist,n+q@V(-.087,-.411,.197),p,rebuild=True)
            spider.wrist(-1,q@V(.841,.237-.293*drop,-.733),q@V(.051,.829,.726),.639*p)
            spider.fingers(-1,(.86,.92,.88,.79,.74),3.,p)
        arm=spider.at('UpperArm.L')
        spider.ik(1,False,arm+q@V(.329+.03*drop,-.075+.104*drop-.151*ease(f,1917,1923),-.156),
               arm+q@V(.215,-.047,-.318),.945*load,rebuild=True)
        spider.wrist(1,q@V(.113,-.419,-.578),q@V(.215,.587,-.04),load)
        spider.fingers(1,(.774,.81,.83,.78,.658),3.2,load)
        spider.write()
        h.rotate('Head',h.rot('Head')@R(-1.+4.*sin(f*.8),8.+5.*drop+3.*sin(f*.54),-8.*roll))
        h.write()
        c.d.push('shift_x',f,(c.sx-.032+.011*ease(f,1902,1912),),(o.data.shift_x,))
        c.d.push('dof.focus_distance',f,(2.267+.188*(1.-p)-.094*ease(f,1908,1923),),(o.data.dof.focus_distance,))
        c.d.push('shift_y',f,(c.sy+.024+.031*drop,),(o.data.shift_y,))
        c.write(l=c.l*1.047)
    o.data.dof.aperture_fstop=3.06
    s.render.motion_blur_shutter=.45
    for ob in s.objects:
        if ob.type=='CURVE' and 'tension' in ob.name.lower():ob.data.bevel_depth*=1.75
        if ob.type=='LIGHT' and any(t in ob.name.lower() for t in ('kicker','cloud','west','window return')):ob.data.energy*=.63
    area(s,'Open sun • high left',(-2.31,-.07,4.18),(0.,-.993,1.994),(.7,1.7),51.,(1.,.858,.748),114)
    area(s,'Shadow • velvet return',(.517,1.298,3.47),(0.,-1.27,1.77),(1.11,.225),3.8,(1.,.821,.674),85)
def cut40(s,bank,r):
    c=s.camera;d=bank(c.data)
    for f in range(1959,1985):
        a=Camera(c,bank(c),d,f)
        t=ease(f,1974,1984)
        d.push('shift_x',f,(a.sx-.0265-.039*t,),(c.data.shift_x,))
        d.push('shift_y',f,(a.sy+.014-.021*t,),(c.data.shift_y,))
        a.write(l=a.l*(.96+.026*ease(f,1964,1970)))
    c.data.dof.aperture_fstop=5.17;s.render.motion_blur_shutter=.426
    for m in bpy.data.materials:
        if not m.node_tree:continue
        for a in m.node_tree.nodes:
            if a.type!='BSDF_PRINCIPLED':continue
            if 'Nested vanes' in m.name or 'Elastomer' in m.name:
                a.inputs['Specular IOR Level'].default_value=.117;a.inputs['Roughness'].default_value=.482
            if 'microgrid' in m.name:
                a.inputs['Roughness'].default_value=.344
                a.inputs['Specular IOR Level'].default_value=.428
    area(s,'Blade • behind',(-.27,.624,.34),(0.,.529,.161),(.102,.38),.334,(.629,.78,1.),116)
    area(s,'Reflection • loaded sky',(.237,.376,.295),(.075,.526,.157),(.079,.093),.15,(1.,.937,.85),78)
def cut57(s,bank,r):
    for o in s.objects:
        if o.type=='LIGHT':
            k=o.name.lower()
            if 'sky' in k and any(v in k for v in ('ceiling well','east return','window edge','low fill')):o.data.energy*=.316
            if 'plasma bounce' in k or 'moving spill' in k:o.data.color=(.093,.489,1.)
        if o.type=='CAMERA':
            if o.name.startswith('57'):
                o.data.dof.aperture_fstop=6.9
                for f in range(2747,2779):
                    c=Camera(o,bank(o),bank(o.data),f)
                    w=ease(f,2764,2777)
                    c.write(l=c.l*1.051)
                    c.d.push('shift_x',f,(c.sx-.067+.089*w,),(o.data.shift_x,))
                    c.d.push('shift_y',f,(c.sy-.019+.065*w,),(o.data.shift_y,))
            if o.name.startswith('58'):
                for f in range(2779,2806):
                    c=Camera(o,bank(o),bank(o.data),f)
                    over=beat(f,2780,2784,2788,2794)
                    drift=1.-ease(f,2790,2798)
                    c.d.push('shift_x',f,(c.sx-.073*drift-.1*over,),(o.data.shift_x,))
                    c.write(l=c.l*(.949-.206*over))
        if o.type=='CURVE' and any(k in o.name.lower() for k in ('spark','arc','bolt','crackle','discharge')):o.data.bevel_depth*=.752
    # Physical side bounce through the fingers. A cyan fill, not neutral varnish.
    area(s,'Crossfire',(-.422,.769,.143),(-.074,1.456,.039),(.039,.357),.583,(.067,.536,1.),105)
    area(s,'Cloud break',(-.997,1.977,.843),(-.05,1.5,-.047),(.216,.759),4.89,(.412,.867,1.),98)
    area(s,'Capillary light',(-.281,.089,-.129),(.017,.558,.068),(.046,.137),.265,(.086,.653,1.),79)
    for m in list(bpy.data.materials):
        if not m.node_tree:continue
        for z in m.node_tree.nodes:
            if z.type=='EMISSION' and any(w in m.name.lower() for w in ('plasma','arc','flash','ion','bolt')):
                z.inputs['Color'].default_value=(.293,.783,1.,1.)
                if not z.inputs['Strength'].is_linked:z.inputs['Strength'].default_value*=.67
def apply(scene,ctx):
    n=ctx['take'];r=dict(actors=[],preserved=[],dermis=[],stage=n);banks={}
    def bank(o):
        if o not in banks:banks[o]=Tracks(o,ctx['start'],ctx['end'],{m.frame for m in scene.timeline_markers if m.camera}|{ctx['start']})
        return banks[o]
    if n in ('Crush','Arrival'):
        for m in bpy.data.materials:
            if not m.node_tree:continue
            if any('Epidermis' in z.label for z in m.node_tree.nodes) or any(v in m.name.lower() for v in ('epiderm','dermi','cheek','face •','olive','hulk skin','skin •','skin   /')):
                if chipped(m,n=='Arrival'):r['dermis'].append(m.name)
    {'Arrival':cut38,'Crush':cut57,'Mask':cut40}[n](scene,bank,r)
    r['curves']=sum(b.commit() for b in banks.values());return r
