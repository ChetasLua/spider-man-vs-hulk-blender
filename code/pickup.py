"""Handheld pickup. The camera pushes in against the pull of the web, 
loosens for the arms, and very gently lowers on the last suspended look.
All moves are on the real lens; the plate is never consulted.
"""
import bpy, numpy as np
from lab import blocks
from cues import alter
from keyring import scale
TRIMS={
14:[(765,-.156,.048,1.064),(769,-.074,.019,1.016),(773,.003,.015,1.04),(778,.041,.011,1.02),(786,.029,.012,1.011),(790,.026,.005,1.007),(795,.003,.006,1.037),(800,.029,.048,1.131),(804,.044,.112,1.262),(807,.035,.088,1.26),(812,.022,.091,1.219),(816,.025,.074,1.122),(820,.015,.047,1.043),(825,.007,.039,.943),(828,.017,.041,.831),(832,.029,.033,.849),(839,.033,.043,.883)],
35:[(1817,-.009,.003,1.015),(1820,-.005,-.002,1.004),(1827,.026,-.012,.989),(1834,.021,-.012,.987),(1844,.018,-.017,.992)],
66:[(3132,-.007,-.005,.976),(3143,-.006,-.004,.974),(3155,.0,-.004,.976),(3163,.001,-.001,.983),(3187,.006,.005,.978)],
68:[(3269,.009,-.006,1.003),(3276,.005,-.009,1.006),(3295,.011,-.003,1.002),(3315,.009,.001,.996),(3347,.021,.005,1.008)]}
def apply(s,ctx):
    if s.get('Lens • pickup'):return {}
    ret={}
    for n,a,b,h in blocks(ctx):
        if n not in TRIMS:continue
        s.frame_set(h);bpy.context.view_layer.update()
        cam=s.camera.data
        knots=np.asarray(TRIMS[n],dtype=float)
        x={};y={};z={}
        for i in range(a-1,b+2):
            u,v,w=[float(np.interp(i,knots[:,0],knots[:,j])) for j in (1,2,3)]
            if i<a or i>b:u,v,w=0.,0.,1.
            x[i]=-u;y[i]=v;z[i]=w if cam.type!='ORTHO' else 1./w
        ret[str(n)]={'cam':cam.name,'x':alter(cam,'shift_x',x,False),'y':alter(cam,'shift_y',y,False),'z':alter(cam,'ortho_scale' if cam.type=='ORTHO' else 'lens',z,True)}
    s.frame_set(ctx['start']);bpy.context.view_layer.update()
    s['Lens • pickup']='v1.1 • clocked offset after base move'
    return ret
