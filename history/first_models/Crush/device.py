"""The approved 81-object gauntlet, with independent take, pressure damage and spall."""
from cue import *
import attach, forge as g
import random
# Follower carriage, opposed jaws, brake, display, arc strength, deformation.
CONTROL=[
 (2747,.921,.061,.035,1.,.647,.02),(2750,.968,.035,.023,1.,.87,.065),
 (2753,.922,.043,.034,1.,.631,.092),(2757,.888,.048,.032,1.,.775,.124),
 (2759,.916,.058,.025,1.,.743,.152),(2762,.824,.033,.026,1.,.926,.183),
 (2766,.853,.049,.032,1.,.681,.202),(2770,.931,.057,.039,1.,.869,.226),
 (2775,.861,.032,.024,1.,.942,.257),(2778,.874,.024,.043,1.,.794,.28),
 (2779,.876,.045,.026,1.,.679,.28),(2784,.876,.071,.034,1.,.704,.31),
 (2787,.985,.132,.083,1.,.891,.213),(2790,.87,.046,.078,1.,.775,.304),
 (2792,.674,.061,.074,1.,.713,.46),(2794,.563,.043,.052,1.,.846,.527),
 (2796,.331,.016,.09,1.,.968,.639),(2797,.184,.0,.362,1.,1.,.758),
 (2798,.075,.128,.849,.891,1.,.864),(2799,.0,.304,1.,.735,1.,.978),
 (2800,.0,.156,.873,.454,1.,1.),(2802,.0,.027,.371,.016,.618,1.),
 (2805,.0,.0,.058,.0,.439,1.)]
def grip(scene):
    mount,ctrl,module=attach.mount(scene=scene,link=False)
    base=mount.users_collection[0];base.name='03   /   Device  •  collapse'
    mount.name='GX | Choreography • wrist axis'
    ctrl['Take']='S57 / S58   •   full travel, buckled carrier, impact'
    attach.release_action(ctrl)
    g.prop(ctrl,'pressure',0.,0.,1.,'Mechanical strain on the housing. Shell collapse survives the flare.')
    for f in ALL:
        loc,rot=C[f].weapon()
        key(mount,f,loc,rot)
    linear(mount);action_name(mount,'Contact | GX flange • wrist path')
    for row in CONTROL:
        for name,val in zip(['deploy','jaw','grip','panel','charge','pressure'],row[1:]):
            ctrl[name]=float(val);ctrl.keyframe_insert(data_path='["'+name+'"]',frame=row[0])
    action_name(ctrl,'GX | 57–58 • brace / pull / compression / loss')
    # Deform the captive model below the independent trajectory. Driver source on the root
    # retains the library's five original mechanisms; no baked image swap at the flash.
    for i,travel in enumerate([.269,.384,.231]):
        g.drive(ctrl,'scale',i,ctrl,'1.-%.5f*pressure*pressure'%travel,['pressure'])
    for o in list(module.all_objects):
        if o.type!='MESH':continue
        cluster=o.name.split(' |')[0]
        if cluster[:2] not in {'24','25','33','36','37','38','39','32'}:continue
        side=-1 if '.R' in cluster or 'Lower' in o.name else 1
        amp=.141 if 'Crown' in o.name else .081
        if cluster[:2] in {'38','39'}:amp=.24
        g.drive(o,'rotation_euler',2,ctrl,'%.5f*pressure*pressure'%(amp*side),['pressure'])
        g.drive(o,'rotation_euler',0,ctrl,'%.5f*pressure*pressure'%(-.092*side),['pressure'])
    # The fabric visible through the inner carriage in S57.
    ma=g.material('Crush | glove • carmine',(.164,.009,.015),.058,.517,1.,.00027,1396)
    trim=g.material('Crush | glove • charcoal rubber',(.012,.014,.019),.11,.427,.35,.00006,918.)
    hand=g.Forge()
    hand.pin((-83,0,0),(102,0,0),42.,ma,54,r2=49.)
    hand.pin((83,0,0),(158,0,0),50.,ma,54,r2=39.)
    for x in [39,66,101,126]:
        hand.loop((x,0,0),X,1.9,44,49.7,trim,58)
    h=hand.bake('Glove  |  fitted inner liner',base,mount,.71,2)
    hide_outside(h,2747,2798)
    # A raised upper compressor and its paired slotted arms are visible in the macro angle.
    q=g.Forge()
    jacket=bpy.data.materials['GX 07 / midnight lacquer'];gold=bpy.data.materials['GX 01 / burnished brass']
    dark=bpy.data.materials['GX 10 / black socket'];iron=bpy.data.materials['GX 06 / blackened steel']
    nickel=bpy.data.materials['GX 04 / machine nickel']
    for side in [-1,1]:
        v=V((44,28*side,106));w=V((-42,28*side,69))
        q.pill(v,w,13.8,12.6,jacket)
        q.pill(v+Y*side*7,w+Y*side*7,9.7,2.9,iron)
        q.pill(v.lerp(w,.19)+Y*side*9,v.lerp(w,.81)+Y*side*9,4.06,2.7,gold)
        q.pill(v.lerp(w,.211)+Y*side*11,v.lerp(w,.779)+Y*side*11,2.08,1.4,dark)
        for p in [v,w,v.lerp(w,.24)]:
            q.disk(p+Y*side*11,Y,7.16,8.06,iron)
            q.loop(p+Y*side*15,Y,1.77,3.71,5.07,nickel,22)
            q.bolt(p+Y*side*15.1,Y*side,3.94,1.21,jacket,dark)
    q.bake('GX | Pressure • twin upper links',base,ctrl,.847,3)
    for o in list(module.all_objects):
        if o.name.startswith(('30 | Dorsal crown','31 | Crown • guides','GX Crown • trunnion')):
            o.location+=V((.027,0.,.02))
        if o.name.startswith('32 | Dorsal dogbone'):
            o.location+=V((0.,0.,.009))
    # Impact: little cover plates eject from the crown and the cracked display in ballistic arcs.
    rng=random.Random(384)
    for j in range(19):
        q=g.Forge();w=rng.uniform(3.6,12.);h=rng.uniform(4.7,21.3)
        ma=bpy.data.materials['GX 02 / pale gilt edges' if j%3==1 else ('GX 04 / machine nickel' if j%2 else 'GX 07 / midnight lacquer')]
        q.box((0,0,0),(h,w,rng.uniform(1.2,5.2)),ma)
        ob=q.bake('Chip  |  '+str(j+1).zfill(2),base,None,.32,2)
        birth=rng.choice([2795,2796,2797,2797,2798,2799,2800])
        p,m=C[birth].weapon()
        p+=m@V((rng.uniform(-.046,.147),rng.choice([-.06,.061]),rng.uniform(-.03,.06)))
        v=unit((rng.uniform(-1.3,1.3),rng.uniform(-.33,.76),rng.uniform(-.931,1.26)))*rng.uniform(.021,.101)
        spin=unit((rng.uniform(-1.,1.),rng.uniform(-1.,1.),rng.uniform(-1.,1.)))
        speed=rng.uniform(.42,1.13)
        for f in [birth-1,birth,birth+1,birth+2,birth+3,birth+4,birth+6,birth+8,birth+10]:
            a=f-birth
            key(ob,f,p+a*v-Z*(.0028*a*a),Quaternion(spin,a*speed)@m.to_quaternion(),.0001 if a<0 else 1.)
        hide_outside(ob,birth,2805)
    print('GX',len(module.all_objects),'parts,',len(CONTROL),'pressure cues',flush=True)
    return mount,ctrl,module

