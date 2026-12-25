"""The retrieval. Build inside Blender 4.5 LTS with the included keyed metre-scale choreography."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'Relay'),str(HERE.parent/'Unit'),str(HERE.parent/'Gauntlet')]
from stage import *
import retrieval,dress
opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
data={int(f):q for f,q in json.loads((HERE/'reference'/'bearing.json').read_text()).items()}
def newcam(sc,c,frame,name):
    d=bpy.data.cameras.new(name);d.lens=35.;d.clip_start=.012;d.clip_end=190.;d.display_size=.12
    d.sensor_fit='HORIZONTAL';d.sensor_width=36.;d.passepartout_alpha=1.
    q=ob(c,name,d);marker=sc.timeline_markers.new(name,frame=frame);marker.camera=q
    return q
def screen(f,u,v,d):
    q=data[f];F=q['lens']*960./36.
    return V(q['eye'])+M(q['axes'])@V(((u-480.)*d/F,d,(270.-v)*d/F))
def emit(n,rgb,brightness):
    if n in bpy.data.materials:return bpy.data.materials[n]
    m=bpy.data.materials.new(n);m.diffuse_color=color(rgb);m.use_nodes=True;g=m.node_tree;g.nodes.clear()
    e=g.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=color(rgb);e.inputs[1].default_value=brightness
    e.location=(-265,142);a=g.nodes.new('ShaderNodeOutputMaterial');g.links.new(e.outputs[0],a.inputs[0])
    if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
def hall(sc):
    c=coll(sc,'08–09   /   Insurer   ·   window and ceiling')
    ivory=mat('Pressed tin',(.274,.281,.259),.018,.758,.57,.00034,184.)
    green=mat('Shadow wall',(.063,.107,.115),.21,.585,.96,.00027,575.)
    frame=mat('Lacquer   /   Iron',(.044,.068,.078),.699,.39,.561,.00014,465.)
    glass=emit('Veiled sky',(.978,.985,1.),14.95)
    blind=mat('Veiled slats',(.57,.543,.459),.086,.414,.4,.00032,313.)
    bs=blind.node_tree.nodes.get("Principled BSDF");bs.inputs["Emission Color"].default_value=(.813,.887,.986,1.);bs.inputs["Emission Strength"].default_value=4.859
    daylight=emit('Clear sky',(.628,.911,.986),10.317)
    for ori,base in [(0,V((0.,15.1,0.))),(90,V((-3.4,10.4,0.))),(-90,V((3.4,10.4,0.)))]:
        q=R(0,0,ori)
        def panel(n,x,y,z,dx,dy,dz,m,edge=.005,bias=0.):
            return board(c,n,base+q@V((x,y,z)),(dx,dy,dz),m,q@R(z=bias),edge)
        panel('Jamb',0.,-.094,3.98,10.,.195,.551,green)
        panel('Sill',0.,-.094,.395,10.,.195,.79,green)
        for j in range(-2,3):
            x=j*2.068-.144
            panel('Plate glass',x,.096,2.268,1.797,.041,3.11,glass if ori!=90 else daylight)
            panel('Concrete pier',x-.984,-.079,2.26,.322,.326,3.23,green)
            panel('Reveal',x-.818,-.107,2.26,.05,.152,3.18,frame)
            panel('Reveal',x+.849,-.107,2.26,.052,.152,3.18,frame)
            for k in range(12):
                px=x-.75+k*.135
                if k in (0,4,8):panel('Mullion',px,-.034,2.28,.019,.044,3.,frame,.001)
                if k not in (2,7):panel('Vertical blinds',px,-.089,2.28,.126,.008,3.07,blind,.002,33.+18.*sin(j+k))
            for z in [1.31,2.12,3.12]:panel('Tie bar',x,.0,z,1.697,.057,.016,frame,.002)
    board(c,'Nave',(.0,9.382,4.336),(7.68,12.56,.15),frame)
    for i in range(-3,4):
        for j in range(7):
            x=i*1.048;y=5.96+j*1.41
            board(c,'Acoustic ceiling',(x,y,4.253),(1.041,1.401,.072),ivory,bev=.004)
            if i%2==0 and j%2==0:
                board(c,'Ballast',(x,y,4.21),(.595,.56,.044),frame,bev=.004)
                for k in range(6):board(c,'Louver',(x-.223+k*.09,y,4.181),(.065,.491,.02),ivory,bev=.003)
    for i in [0.,-3.,3.]:board(c,'Beam',(i,9.5,4.113),(.183,13.93,.22),green)
    board(c,'West end',(.0,4.219,2.227),(8.103,.147,4.57),green)
    board(c,'Terrazzo',(.0,10.122,-.095),(7.518,11.446,.182),ivory)
    for o in list(c.objects):
        if o.type=='MESH':o.visible_shadow=False
    lamp(c,'Welder   /   theatre left',(2.422,10.483,3.641),(-.2,11.31,2.99),13.,1.391,(.584,.811,.994),1.51)
    lamp(c,'Hard light   /   east bank',(-1.593,13.939,3.827),(-.18,11.982,2.34),203.,2.053,(.776,.917,1.),1.37)
    lamp(c,'Cold rim   /   radiator',(-1.37,10.797,3.142),(-.36,12.123,2.277),19.,1.165,(.473,.746,1.),1.35)
    lamp(c,'Spill   /   exposed tungsten',(.097,10.37,1.805),(.207,11.755,2.951),6.,1.098,(1.,.67,.48),.37)
    hot=lamp(c,'Kicker   /   wet muscle',(-.761,13.588,3.207),(-.22,11.911,2.256),131.,.919,(.863,.941,1.),.157)
    for o in list(c.objects):show(o,481 if o==hot else 472,519)
    # Radiant emitter and cross-fin geometry at the elevator end; keyed only in view 8.
    lens=emit('Prism   /   arc',(.437,.838,1.),652.)
    fx=emit('Prism   /   shaft',(.113,.481,1.),10.)
    l=board(c,'Emergency spot',(0.,0.,0.),(.115,.031,.135),lens,bev=.012)
    fl=board(c,'Lens scatter',(0.,0.,0.),(1.453,.015,.0132),fx,bev=.001)
    for o in [l,fl]:
        for f in range(472,481):
            u,v=I([(472,197.,310.),(474,226.,309.),(476,196.,320.),(478,168.,301.),(480,165.,300.)],f)
            tx(o,f,screen(f,u,v,3.42),M(data[f]['axes'])@R(y=2.4))
        linear(o);show(o,472,480)
    return c
def animate(sc,ctrl,web):
    c=coll(sc,'08   /   Receive   ·   web recoil')
    p0={};p1={}
    for f in range(456,520):
        if f<472:
            p,r=retrieval.seat(f);size=1.;lev=.942 if f<=459 else .885;red=.0 if f<=459 else .38;press=0.
        else:
            raw=data[f];p=V(raw['module']);r=M(raw['socket']);size=1.539
            lev,red,press=I([(472,.772,.28,.0),(481,.939,.12,.0),(485,.872,.11,.0),
                 (496,.921,.21,.161),(498,.928,.18,.374),(501,.0,.14,.4),(504,.0,.11,.401),
                 (505,1.,.12,.512),(507,.0,.12,.644),(508,.996,.174,.761),(510,.62,.216,.741),
                 (511,.0,.441,.681),(512,.91,.366,.821),(513,.0,.361,.41),(519,.0,.25,.0)],f)
            if f<481:
                if f<=478:
                    u,v,d,roll=I([(472,-871.,914.,.712,-640.),(474,-472.,785.,.841,-461.),(476,-68.,527.,.983,-287.),(477,134.,396.,1.185,-218.),(478,333.,228.,1.362,-65.)],f)
                    p=screen(f,u,v,d);r=M(raw['axes'])@R(67.,roll,-41.)
                if f<=478:p0[f]=p+r@V((0.,.0075,.004));p1[f]=V(raw['hand'])
        if f in [472,481]:tx(ctrl,f-.38,p,r,size)
        tx(ctrl,f,p,r,size)
        for n,x in [('level',lev),('failure',red),('press',press)]:
            ctrl[n]=float(x);ctrl.keyframe_insert(data_path='["'+n+'"]',frame=f)
    linear(ctrl)
    for j in range(3):
        pp={f:v+.0027*(j-1)*Z for f,v in p0.items()};retrieval.cable(c,11+j,pp,p1,web,.00126 if not j else .00073,1.1+j,1.8)
def main():
    sc=dress.scene('RECOVERY   /   S07 · S08 · S09',456,519,ev=-2.095,blur=.305)
    sc.render.resolution_y=2160;sc.view_settings.look='AgX - Medium High Contrast'
    bg=sc.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.64,.82,.961,1.);bg.inputs['Strength'].default_value= .047
    c=coll(sc,'00   /   The cut   ·   three taking cameras')
    a=newcam(sc,c,456,'07  |  Pickup   •   63.675 mm');b=newcam(sc,c,472,'08  |  Receive   •   32 mm')
    d=newcam(sc,c,481,'09  |  Press   •   33–37 mm');sc.camera=a
    web=retrieval.pull(sc,a)
    be=append(sc,HERE.parent/'Relay'/'Beacon.blend','BEACON   /   Contact module')
    ctrl=be.all_objects['BEACON | CONTROL'];animate(sc,ctrl,web)
    if '--pickup' not in opts:
        c=coll(sc,'01   /   Paired cast   ·   98 bones')
        actors=dress.actors(sc,c,HERE/'reference'/'poses.npz',{0:[(472,519)],1:[(472,519)]},[481],expressions={})
        actors[0].scale=(1.075,)*3;actors[1].scale=(1.135,)*3
        hall(sc)
        for m in bpy.data.materials:
            if 'Moss' not in m.name:continue
            bs=m.node_tree.nodes.get('Principled BSDF')
            if bs:
                bs.inputs['Coat Weight'].default_value=.219;bs.inputs['Coat Roughness'].default_value=.253
                bs.inputs['Roughness'].default_value=.312
                h=bs.inputs.get('Normal')
                if h and h.is_linked:m.node_tree.links.new(h.links[0].from_socket,bs.inputs['Coat Normal'])
    for name in ['Beacon | ruby guide','Beacon | hot cathode']:
        ma=bpy.data.materials.get(name)
        if ma and ma.node_tree.animation_data:
            for dd in ma.node_tree.animation_data.drivers:
                if 'Emission Strength' in dd.data_path or '[27]' in dd.data_path:
                    dd.driver.expression='2.4*('+dd.driver.expression+')'
    for f,row in data.items():
        o=b if f<481 else d;tx(o,f,V(row['eye']),M(row['axes'])@R(90))
        o.data.lens=row['lens'];o.data.keyframe_insert('lens',frame=f)
        o.data.dof.use_dof=True;o.data.dof.aperture_fstop=3.35 if f<481 else 4.81
        o.data.dof.focus_distance=row['depth'] if f<514 else .902
        o.data.dof.keyframe_insert('focus_distance',frame=f)
    for o in [b,d]:linear(o);linear(o.data)
    dress.glowstage(sc,.792,.659,2.425)
    sc.frame_set(487);bpy.context.view_layer.update()
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=6.
            v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    if (HERE/'README.md').exists():bpy.data.texts.new('START HERE').write((HERE/'README.md').read_text())
    if '--gpu' in opts:
        g=bpy.context.preferences.addons['cycles'].preferences;g.compute_device_type='OPTIX';g.refresh_devices()
        for dev in g.devices:dev.use=dev.type=='OPTIX'
        sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=True
    print('RECOVERY',len(sc.objects),sum(len(o.data.vertices) for o in sc.objects if o.type=='MESH'),flush=True)
    if '--test' in opts:
        sc.render.resolution_percentage=16 if '--wide' not in opts else 25
        sc.render.use_motion_blur='--blur' in opts;sc.cycles.samples=2;sc.cycles.device='GPU' if '--gpu' in opts else 'CPU';sc.render.use_persistent_data=True
        sc.render.threads_mode='FIXED';sc.render.threads=4
        for t in opts:
            if not t.isdigit():continue
            sc.frame_set(int(t));sc.render.filepath=str(HERE.parent.parent/'work'/'Recovery'/('c'+t+'.png'))
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Recovery.blend'),compress=True)
if __name__=='__main__':main()

