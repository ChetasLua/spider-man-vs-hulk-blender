"""cc_crush | shots 57 and 58: back-lit dark Hulk, lens blur on the near fists, mist, web lines; milky burst with fine arcs and warm sparks."""
import bpy,math,random,re,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from cc_pressure import Cam,material,plain,string,lamp,holdhide
from cc_kit import gain
from keyring import scale,appearance,curves
A57,B57,A58,B58=2747,2778,2779,2805
SW=2768  # last frame with the glove tucked behind the fists
CRACK=[[(615,235),(612,280),(635,320),(628,380)],[(535,303),(562,290)],[(452,315),(468,340),(455,385),(472,390)],[(575,378),(622,358)],[(630,442),(690,425),(745,408),(750,432)],[(685,435),(717,440),(710,475)],[(692,268),(697,330)],[(625,515),(660,508)]]
def sheet(cam,camob,col,name,x,y,w,h,d,rgb,power,alpha,a,b,noise=None,vis=True):
    def f(nt,bs):
        nt.nodes.remove(bs);L=nt.links;out=nt.nodes['Material Output'];N=lambda k:nt.nodes.new('ShaderNode'+k)
        tc=N('TexCoord');gr=N('TexGradient');gr.gradient_type='SPHERICAL';mp=N('Mapping');mp.inputs['Location'].default_value=(-1,-1,0);mp.inputs['Scale'].default_value=(2,2,0);L.new(tc.outputs['UV'],mp.inputs[0]);L.new(mp.outputs[0],gr.inputs[0])
        r=N('MapRange');r.interpolation_type='SMOOTHERSTEP';L.new(gr.outputs[1],r.inputs[0]);k=N('Math');k.operation='MULTIPLY';k.name='gain';k.inputs[1].default_value=alpha;L.new(r.outputs[0],k.inputs[0]);o=k.outputs[0]
        if noise:
            n=N('TexNoise');n.inputs['Scale'].default_value=noise;n.inputs['Detail'].default_value=5.;L.new(tc.outputs['Generated'],n.inputs[0]);q=N('MapRange');q.inputs[1].default_value=.3;q.inputs[2].default_value=.7;q.inputs[3].default_value=.45;L.new(n.outputs[0],q.inputs[0]);m=N('Math');m.operation='MULTIPLY';L.new(o,m.inputs[0]);L.new(q.outputs[0],m.inputs[1]);o=m.outputs[0]
        t=N('BsdfTransparent');e=N('Emission');e.inputs[0].default_value=(*rgb,1);e.inputs[1].default_value=power;x=N('MixShader');L.new(o,x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);L.new(x.outputs[0],out.inputs[0])
    V=[cam.loc(x+i*w/2,y+j*h/2,d) for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))];me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in V],[],[(0,1,2,3)]);u=me.uv_layers.new(name='UV')
    for q,c in enumerate(((0,0),(1,0),(1,1),(0,1))):u.data[q].uv=c
    m=material(name,f);me.materials.append(m);o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=camob;o.visible_shadow=o.visible_diffuse=o.visible_glossy=False;appearance(o,a,b);return o,m
def glow(name,rgb,e):
    def f(nt,b):
        nt.nodes.remove(b);n=nt.nodes.new('ShaderNodeEmission');n.inputs[0].default_value=(*rgb,1);n.inputs[1].default_value=e;nt.links.new(n.outputs[0],nt.nodes['Material Output'].inputs[0])
    return material(name,f)
def apply(s,ctx):
    if ctx['take']!='Crush' or s.get('cc_crush'):return {}
    out={};col=bpy.data.collections.new('CC   /   Crush');s.collection.children.link(col)
    # skin: the bust falls into shadow, the hands stay a little lighter
    done={}
    for o in s.objects:
        near=bool(re.match(r'(Hand\.R|Keratin|Brachial|Hulk  \|  (Left|Finger))',o.name))
        for sl in (o.material_slots if o.type in('MESH','CURVES') else []):
            m=sl.material
            if not m or not m.use_nodes or not m.name.startswith('H2') or any(k in m.name for k in('Iris','Sclera','Pupil','Enamel','Tear')):continue
            key=(m.name,near)
            if key not in done:
                c=m.copy();c.name='CC / backlit '+m.name[:36];done[key]=c;nt=c.node_tree;t=(.82,.62,.70) if near else (.42,.55,.38)
                for b in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
                    i=b.inputs['Base Color'];mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1.;mx.inputs[7].default_value=(*t,1);mx.inputs[6].default_value=i.default_value
                    if i.is_linked:nt.links.new(i.links[0].from_socket,mx.inputs[6])
                    nt.links.new(mx.outputs[2],i);k=b.inputs['Specular IOR Level']
                    if not k.is_linked:k.default_value*=.5
                    k=b.inputs['Coat Weight']
                    if not k.is_linked:k.default_value*=.4
            sl.material=done[key]
    out['mats']=len(done)
    for key,k in {'window edge':.55,'east return':.4,'low fill':.25,'ceiling well':.6,'Storm • fissure':.45,'Blade over the collar':1.5,'Broken sun':2.}.items():
        for o in s.objects:
            if o.type=='LIGHT' and key in ' '.join(o.name.split()) and '58 •' not in o.name:gain(o,k,A57,B57)
    for m in {sl.material for o in s.objects if o.type=='MESH' and o.name.startswith('S  /') for sl in o.material_slots if sl.material and sl.material.use_nodes and re.search('Structural knit|Cowl|Dorsal|Chest|Panel welt',sl.material.name)}:
        nt=m.node_tree
        for b in [q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']:
            i=b.inputs['Base Color'];mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1.;mx.inputs[7].default_value=(.62,.42,.42,1);mx.inputs[6].default_value=i.default_value
            if i.is_linked:nt.links.new(i.links[0].from_socket,mx.inputs[6])
            nt.links.new(mx.outputs[2],i)
    # --- 57
    s.frame_set(2759);bpy.context.view_layer.update();cam=Cam(s);c57=s.camera;out['c57']=(c57.data.dof.aperture_fstop,len(curves(c57.data,'dof.aperture_fstop')),[round(x,2) for x in c57.matrix_world.to_scale()])
    scale(c57.data,'dof.aperture_fstop',.30);scale(c57.data,'dof.focus_distance',1.14)
    hide=[o for o in s.objects if o.type in('MESH','CURVES','CURVE') and re.match(r'(Glove|0[1-57-9]|[123]\d[. ]|GX \| Pressure|GX3 · (Twin|Latch|Nickel))',o.name)];holdhide(s,hide,A57,SW);out['glove']=len(hide);s.frame_set(2759);bpy.context.view_layer.update()
    sheet(cam,c57,col,'CC / glove glare',640,575,420,250,.44,(.50,.80,.80),.75,.5,A57,SW)
    sheet(cam,c57,col,'CC / mist behind the fists',620,470,1700,520,1.15,(.34,.50,.53),.55,.42,A57,B57,3.)
    sheet(cam,c57,col,'CC / mist in front',240,600,1100,560,.24,(.22,.60,.66),.6,.30,A57,B57,2.4)
    MW=material('CC / web line',plain((.30,.36,.35),.6,.3));pec=next(o for o in s.objects if 'Pectoral' in o.name);bv=BVHTree.FromObject(pec,bpy.context.evaluated_depsgraph_get());Mi=pec.matrix_world.inverted();e=cam.m.translation;n=0;rng=np.random.default_rng(57)
    for way in ([(1262,228),(1215,300),(1168,409),(1118,525),(1090,610)],[(1310,244),(1262,330),(1215,420),(1165,560),(1140,640)],[(1215,212),(1175,280),(1130,360),(1075,480)],[(1330,250),(1300,300),(1200,470),(1120,650)],[(556,195),(562,260),(566,345)]):
        P=np.array(way,float);u=np.linspace(0,len(P)-1,40);X=np.interp(u,range(len(P)),P[:,0])+np.convolve(rng.normal(0,7,40),np.ones(9)/9,'same');Y=np.interp(u,range(len(P)),P[:,1]);ln=[]
        for x,y in zip(X,Y):
            h=bv.ray_cast(Mi@e,(Mi.to_3x3()@(cam.world(x,y,1.)-e)).normalized())
            if h[0] is not None:
                w=pec.matrix_world@h[0];ln.append(w+(e-w).normalized()*.004)
        if len(ln)<5:continue
        o=string(s,col,'CC / web line',ln,cam.r(1.0,2.1),MW);m=o.matrix_world.copy();o.parent=pec.parent;bpy.context.view_layer.update();o.matrix_parent_inverse=pec.parent.matrix_world.inverted();appearance(o,A57,B57);n+=1
    out['webs']=n;hair=[o for o in s.objects if o.type in('MESH','CURVES') and 'Groom' in o.name]
    l=lamp(s,col,cam,'CC / hair rim 57',(420,-420,2.75),(790,60,2.2),.35,4.,(.85,.95,1.),A57,B57);q=bpy.data.collections.new('CC rim');[q.objects.link(o) for o in hair];l.light_linking.receiver_collection=q
    l=lamp(s,col,cam,'CC / spark flash 57',(700,560,1.35),(790,150,2.1),.18,1.,(1.,.62,.30),A57,B57)
    for f,k in ((2747,0),(2761,0),(2762,1.2),(2763,2.6),(2764,2.2),(2765,1.),(2767,0),(2778,0)):l.data.energy=k;l.data.keyframe_insert('energy',frame=f)
    for c in curves(l.data,'energy'):
        for k in c.keyframe_points:k.interpolation='LINEAR'
    # --- 58
    s.frame_set(2794);bpy.context.view_layer.update();cam=Cam(s);c58=s.camera
    scale(c58.data,'dof.aperture_fstop',.62)
    for key,k in {'window edge':.7,'shoulder kicker':.5}.items():
        for o in s.objects:
            if o.type=='LIGHT' and key in ' '.join(o.name.split()):gain(o,k,A58,B58)
    rig=next(o for o in s.objects if o.type=='ARMATURE' and o.name.startswith('S58'));pb=rig.pose.bones['Head'];pb.rotation_mode;W={}
    for f in range(A58-1,B58+2):
        s.frame_set(f);bpy.context.view_layer.update();up=s.camera.matrix_world.to_3x3()@Vector((0,1,0)) if f>=A58 and f<=B58 else up_ if f>B58 else cam.m.to_3x3()@Vector((0,1,0));up_=up
        M=rig.matrix_world@pb.matrix;p=M.translation;W[f]=rig.matrix_world.inverted()@(Matrix.Translation(p)@Matrix.Rotation(math.radians(-22),4,up)@Matrix.Translation(-p)@M)
    path='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler'
    for f,M in W.items():
        s.frame_set(f);pb.matrix=M;pb.keyframe_insert(path,frame=f)
    hand=[o for o in s.objects if o.type=='MESH' and o.name.startswith('Hand.R') and 'Shoulder' not in o.name];pos={}
    for f in range(A58,B58+1):
        s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();c=Cam(s);inv=c.m.inverted();P=[]
        for o in hand:
            ev=o.evaluated_get(dg);v=np.empty(len(ev.data.vertices)*3,'f');ev.data.vertices.foreach_get('co',v);T=np.array(inv@ev.matrix_world);P.append(v.reshape(-1,3)[::7]@T[:3,:3].T+T[:3,3])
        P=np.concatenate(P);d=-P[:,2];px=(P[:,0]/d/c.k+.5-c.sx)*1584;py=663*.5-(P[:,1]/d/c.k-c.sy)*1584
        pos[f]=(c,*[np.percentile(px,q) for q in(4,96)],*[np.percentile(py,q) for q in(4,96)],np.percentile(d,4))
    out['fist']={f:[round(float(x),2) for x in pos[f][1:]] for f in(2779,2794,2805)};out['head']=path
    s.frame_set(2794);bpy.context.view_layer.update()
    _,x0,x1,y0,y1,d0=pos[2794];cx,cy=(x0+x1)/2,(y0+y1)/2
    sheet(cam,c58,col,'CC / milk behind the fist',760,330,2600,1300,1.75,(.34,.55,.55),.62,.32,A58,B58,2.2)
    sheet(cam,c58,col,'CC / milk over all',620,300,2200,1100,.20,(.40,.54,.55),.55,.07,A58,B58)
    core,m=sheet(cam,c58,col,'CC / white core',cx-20,cy-30,560,560,max(.2,d0*.95),(.40,.95,1.),1.6,.2,A58,B58)
    k=m.node_tree.nodes['gain'].inputs[1];rn=random.Random(58)
    for f in range(A58,B58+1):k.default_value=.13+.1*rn.random();k.keyframe_insert('default_value',frame=f)
    MA=glow('CC / hair arc',(.10,.78,.82),6.);MH=glow('CC / hot arc',(.42,1.,1.),11.);MS=glow('CC / warm spark',(1.,.50,.22),9.)
    def show(o,a,b):appearance(o,a,b)
    for a in range(A58,B58+1,2):
        c,x0,x1,y0,y1,d0=pos[a];b=min(a+1,B58);cx,cy=(x0+x1)/2,(y0+y1)/2;rx,ry=(x1-x0)/2,(y1-y0)/2
        def walk(x,y,an,n,st,wild):
            L=[]
            for _ in range(n):L.append((x,y));an+=rn.gauss(0,wild);x+=st*math.cos(an);y+=st*math.sin(an)
            return L,an
        def put(L,r,m):
            if len(L)>2:show(string(s,col,'CC / arc',[c.world(x,y,d0*.96) for x,y in L],c.r(r,d0),m),a,b)
        for i in range(7):
            t=rn.uniform(0,2*math.pi);t=t if rn.random()<.5 else rn.uniform(math.pi*.6,math.pi*1.6);x=cx+rx*.85*math.cos(t);y=cy+ry*.85*math.sin(t);L,an=walk(x,y,t+rn.uniform(-1.2,1.2),rn.randint(9,24),11,.55);put(L,rn.uniform(.7,1.3),MA)
            for _ in range(rn.randint(1,3)):
                p=rn.choice(L);put(walk(*p,an+rn.uniform(-1.3,1.3),rn.randint(5,12),9,.6)[0],.55,MA)
        for j,g in enumerate(CRACK):
            if rn.random()<.12:continue
            L=[(x0+(q[0]-440)/290*(x1-x0),y0+(q[1]-205)/375*(y1-y0)) for q in g];U=np.linspace(0,len(L)-1,6*len(L));w=[rn.gauss(0,1.6) for _ in U]
            put([(float(np.interp(k_,range(len(L)),[q[0] for q in L]))+w[i],float(np.interp(k_,range(len(L)),[q[1] for q in L]))+w[-1-i]) for i,k_ in enumerate(U)],rn.uniform(1.,2.),MH)
        for i in range(13):
            x=x0+rn.uniform(.05,.5)*(x1-x0);y=y0+rn.uniform(-60,25);an=rn.gauss(-2.1,.5);l=rn.uniform(8,34);show(string(s,col,'CC / spark',[c.world(x+l*q*math.cos(an),y+l*q*math.sin(an),d0*.98) for q in(0,.5,1)],c.r(rn.uniform(.8,1.7),d0),MS),a,b)
    s0,_=sheet(cam,c58,col,'CC / ember bloom',x0+.3*(x1-x0),y0+10,230,170,max(.2,pos[2794][5]*.97),(1.,.56,.32),1.6,.42,A58,B58)
    ref=pos[2794]
    for o,dd in ((core,max(.2,ref[5]*.95)),(s0,max(.2,ref[5]*.97))):
        a0=Vector(ref[0].loc((ref[1]+ref[2])/2,(ref[3]+ref[4])/2,dd))
        for f in range(A58,B58+1):
            q=pos[f];o.location=Vector(q[0].loc((q[1]+q[2])/2,(q[3]+q[4])/2,dd))-a0;o.keyframe_insert('location',frame=f)
    s['cc_crush']='1';s.frame_set(ctx['start']);bpy.context.view_layer.update();print('AUDIT',out);return out
