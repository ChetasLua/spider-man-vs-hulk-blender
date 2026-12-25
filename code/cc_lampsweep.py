"""cc_lampsweep.py -- FILE FRAME x0 x1 y0 y1 : which lamp paints a patch. Gate fractions. Prints the drop with each lamp off."""
import bpy,sys,os,numpy as np
sys.path.insert(0,'code')
from lab import lampconfig
a=sys.argv[sys.argv.index('--')+1:];f=int(a[1]);x0,x1,y0,y1=map(float,a[2:6])
bpy.ops.wm.open_mainfile(filepath=a[0],load_ui=False);s=bpy.context.scene;s.frame_set(f);lampconfig(s,12,4,14)
def shot():
    s.render.filepath='/tmp/sweep.png';bpy.ops.render.render(write_still=True);im=bpy.data.images.load('/tmp/sweep.png',check_existing=False);w,h=im.size
    p=np.array(im.pixels[:]).reshape(h,w,-1)[::-1,:,:3];bpy.data.images.remove(im);g=round(w/4.8);p=p[h//2-g:h//2+g];H=p.shape[0]
    q=p[int(y0*H):int(y1*H),int(x0*w):int(x1*w)];Y0,Y1,X0,X1=[int(v) for v in ((y0-.12)*H,(y1+.12)*H,(x0-.06)*w,(x1+.06)*w)];g2=p[max(0,Y0):Y1,X0:X1];return float(q.mean())-float((g2.sum()-q.sum())/(g2.size-q.size)),float(p.mean())
b=shot();print('BASE',b)
L=[o for o in s.objects if o.type=='LIGHT' ];R=[]
E=[o for o in s.objects if o.type=='MESH' and not o.hide_render and any(m and m.use_nodes and any(n.type=='EMISSION' for n in m.node_tree.nodes) for m in o.data.materials)]
for o in L+E:
    ad=o.animation_data;act=ad.action if ad else None
    v=o.visible_camera
    if o.type=='LIGHT':
        if o.data.energy==0:continue
    L1=o.type=='LIGHT'
    if L1:
        sv=(tuple(o.data.color),o.data.use_nodes);o.data.color=(0,0,0);o.data.use_nodes=False
    else:o.hide_render=True
    r=shot()
    if L1:o.data.color,o.data.use_nodes=sv
    else:o.hide_render=False
    R.append((b[0]-r[0],b[1]-r[1],o.name))
for d,t,n in sorted(R,reverse=True)[:9]:print('LAMP %.4f all %.4f %s'%(d,t,n))
