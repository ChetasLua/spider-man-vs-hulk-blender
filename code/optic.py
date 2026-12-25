"""Lens department. Fit only existing physical camera channels. Blender 4.5 native."""
from keyring import scale,follow,appearance
from cues import alter,animated
from lab import blocks
import json,math,bpy,numpy as np
from pathlib import Path
from mathutils import Vector
TABLE=json.loads(Path('analysis/Lens_knots.json').read_text())
# Low shutter angles for contacts are deliberately shorter than aerial shots.
FSTOP={1:2.65,2:2.18,3:3.71,4:3.06,5:3.34,6:4.31,7:3.59,8:2.17,9:5.91,10:2.96,11:2.47,12:2.18,13:2.57,14:2.974,15:3.64,16:2.674,17:2.917,18:2.34,20:2.14,21:1.67,22:1.35,23:1.55,24:3.39,25:2.73,26:6.26,27:3.92,28:4.71,29:3.63,30:2.89,31:2.875,32:3.926,34:4.61,35:5.91,36:2.35,37:3.11,38:2.81,40:3.811,42:3.53,43:4.34,44:4.67,45:2.052,46:2.41,47:2.615,48:3.34,49:3.12,50:2.57,51:4.9,52:5.89,53:2.08,54:3.74,55:2.97,56:3.26,57:6.78,58:3.46,59:1.826,60:1.97,61:1.973,62:2.95,63:2.1,64:2.24,65:2.235,66:12.57}
MARK={1:('Hulk','Eyes • pupils',-.107),4:('Spider','',.04),12:('Hulk','',.031),13:('Spider','',-.116),43:('Hulk','',0.),44:('Hulk','',0.),49:('Hulk','',-.237),50:('Hulk','',.088)}
PROTECT={49,50,51,59,61,62,63,64,65,3,4,5,6,14,19,22,23,24,25,26,27,28,29,31,32,35,37,39,40,41,45,46,47,48,56,57,58,66,67,68,69}
# Small principal point and focal length corrections. Positive x moves the actor right,
# positive y lowers the actor. Units are fractions of image width, not height.
MARKS={1:(.005,-.004,1.002),2:(-.015,-.014,1.017),6:(.005,-.002,.982),14:(.002,-.003,1.009),18:(-.006,0.,1.02),21:(.006,-.004,.981),38:(-.008,.002,1.0),39:(.001,-.002,.992),41:(.002,-.005,.99),52:(0.,.004,1.015),53:(.004,-.002,.998),56:(.01,-.002,1.021),65:(.003,.001,1.015),66:(.002,0.,.999),68:(.007,-.003,.995),69:(-.002,0.,1.)}
def shutter(i):
    t={1:.39,2:.324,3:.402,4:.302,5:.422,6:.303,7:.276,8:.494,9:.272,10:.482,11:.511,12:.433,13:.326,14:.361,15:.371,16:.397,17:.376,18:.403,19:.31,20:.36,21:.31,22:.498,23:.413,24:.39,25:.433,26:.442,27:.563,28:.473,29:.52,30:.487,31:.612,32:.354,33:.423,34:.517,35:.359,36:.56,37:.496,38:.417,39:.342,40:.327,41:.358,42:.382,43:.413,44:.399,45:.486,46:.506,47:.462,48:.527,49:.385,50:.388,51:.337,52:.413,53:.357,54:.459,55:.392,56:.334,57:.331,58:.378,59:.45,60:.361,61:.342,62:.392,63:.329,64:.383,65:.304,66:.324,67:.35,68:.426,69:.35}
    return t[i]
def finish(s,t):
    # A small amount of native optical diffusion alongside the original direct light.
    s.render.use_compositing=True;s.use_nodes=True;g=s.node_tree
    dst=next((x for x in g.nodes if x.type=='COMPOSITE' and getattr(x,'is_active_output',True)),None)
    if not dst:dst=next((x for x in g.nodes if x.type=='COMPOSITE'),None)
    if not dst or not dst.inputs[0].is_linked:return False
    pin=dst.inputs[0];feed=pin.links[0].from_socket
    blur=g.nodes.new('CompositorNodeBlur');blur.name='R3 | Low diffusion';blur.label='1/8 pearlescent • lens scattering';blur.filter_type='FAST_GAUSS'
    if hasattr(blur,'use_relative'):blur.use_relative=False
    if hasattr(blur,'size_x'):blur.size_x=3;blur.size_y=3
    if blur.inputs.get('Size'):
        try:blur.inputs['Size'].default_value=(2.65,2.65)
        except:pass
    blur.location=dst.location+Vector((-80,-165));g.links.new(feed,blur.inputs['Image'])
    mix=g.nodes.new('CompositorNodeMixRGB');mix.name='R3 | Diffusion fraction';mix.label='Retain a sharp optical core'
    mix.inputs[0].default_value=.108 if t in ('Snarl','Resolve','End','Reflection','Mask','Strain','Pressure') else .197
    g.links.new(feed,mix.inputs[1]);g.links.new(blur.outputs[0],mix.inputs[2])
    mix.location=dst.location+Vector((204,36))
    dst.location.x+=498;g.links.new(mix.outputs[0],pin)
    return True
def apply(s,ctx):
    t=ctx['take'];col=bpy.data.collections.new('13  /  Optical bench • AC marks');s.collection.children.link(col)
    allcams={};meta={};cams={};dof={};shuts={};org=s.render.motion_blur_shutter
    for i,a,b,h in blocks(ctx):
        # The longest camera mark of a shot may be outside a half-stage.
        z=min(b,max(a,h));s.frame_set(z);bpy.context.view_layer.update()
        c=s.camera;d=c.data;cams[d.name]=d
        # Include every editorial camera marker inside this range even on whip pans.
        spans=[(a,c)]
        mks=sorted([(m.frame,m.camera) for m in s.timeline_markers if m.camera and a<m.frame<=b],key=lambda z:z[0])
        if mks:
            s.frame_set(a);spans=[(a,s.camera)]+mks;s.frame_set(z)
        sh=TABLE[str(i)];q=np.asarray(sh['track'],dtype='f')
        weight=0 if i in PROTECT else min(.899,sh['mean_gain']*10+.11)
        bias=MARKS.get(i,(0.,0.,1.))
        row=dict(camera=c.name,correct=weight,aperture=FSTOP.get(i,'hold'),shutter=shutter(i))
        meta[i]=row
        for ix,(lo,o) in enumerate(spans):
            hi=spans[ix+1][0]-1 if ix+1<len(spans) else b;d=o.data;cams[d.name]=d
            if d.name not in allcams:allcams[d.name]=[{}, {}, {}]
            e=allcams[d.name]
            for f in range(lo,hi+1):
                xx,yy,zoom=[np.interp(f,q[:,0],q[:,j]) for j in (1,2,3)]
                e[0][f]=-float(xx)*weight-bias[0];e[1][f]=float(yy)*weight+bias[1]
                mag=max(.932,min(1.095,bias[2]*(1.+weight*(float(zoom)-1.))))
                e[2][f]=mag if d.type!='ORTHO' else 1./mag
                # Close the shutter immediately across unrelated camera cuts.
                shuts[f]=min(.142,shutter(i)) if (f==a or f==b) and b-a>3 else shutter(i)
            if i in MARK and not d.dof.use_dof and len(spans)==1:
                row['follow']=follow(s,col,*MARK[i])
            if i==55 and not d.dof.use_dof:
                d.dof.use_dof=True;d.dof.focus_distance=6.85
            if i in FSTOP and d.dof.use_dof and d.name not in dof:
                fstop=FSTOP[i];old=max(.1,d.dof.aperture_fstop)
                scale(d,'dof.aperture_fstop',fstop/old)
                d.dof.aperture_blades=8;d.dof.aperture_ratio=1.106;d.dof.aperture_rotation=math.radians(17.)
                dof[d.name]=fstop
    for name,(x,y,zoom) in allcams.items():
        d=cams[name]
        alter(d,'shift_x',x,False);alter(d,'shift_y',y,False)
        alter(d,'ortho_scale' if d.type=='ORTHO' else 'lens',zoom,True)
    r=s.render;r.use_motion_blur=True
    act=animated(s,'render.motion_blur_shutter')
    if not isinstance(act,str):
        if act:act.mute=True
        if act:
            # Unmute and replace the old shutter channel only, not exposure or lens decisions.
            act.mute=False
            for k in list(act.keyframe_points)[::-1]:act.keyframe_points.remove(k,fast=True)
        for f,v in sorted(shuts.items()):
            if shuts.get(f-1)==v and shuts.get(f+1)==v:continue
            s.render.motion_blur_shutter=v;s.keyframe_insert(data_path='render.motion_blur_shutter',frame=f,group='R3 / Lens')
        ch=animated(s,'render.motion_blur_shutter')
        if ch and not isinstance(ch,str):
            for k in ch.keyframe_points:k.interpolation='LINEAR'
    s.frame_set(ctx['start']);bpy.context.view_layer.update()
    return {'lens':meta,'filter':finish(s,t)}
