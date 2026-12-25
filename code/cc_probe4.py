import bpy
from mathutils import Vector
P={'Collapse':{2045:[(330,60),(440,90),(400,150),(230,40)],2070:[(320,120),(370,130),(400,90),(420,50),(440,60),(440,170),(470,100),(250,100),(150,20)],2085:[(400,150),(430,60),(420,130),(450,170),(380,110),(330,60)],2100:[(300,60),(340,70),(380,100),(420,60),(450,30),(460,80),(430,150),(470,190),(300,150),(240,60),(150,30)],2115:[(300,100),(360,60),(420,60),(470,100),(340,170),(230,150)],2120:[(300,100),(400,100)]},
'Gravity':{2195:[(200,40),(300,20),(330,40),(350,60),(400,120),(440,40),(280,150),(230,130),(300,80),(260,60),(300,50)],2219:[(200,60),(320,100),(400,60),(440,120),(180,140),(260,140)],2240:[(40,20),(100,100),(300,130),(400,30),(100,30),(250,155),(450,100),(130,100)],2278:[(20,100),(90,100),(120,60),(330,100),(300,30),(300,80),(420,60),(420,180),(50,185),(180,190),(20,20)],2288:[(250,80),(60,60),(400,100)],2296:[(100,50),(20,60),(400,60),(300,80),(330,150),(60,150)],2306:[(60,30),(30,170),(240,30),(260,120),(300,180),(340,30),(230,60)],2317:[(20,150),(100,160),(470,60),(440,20),(60,185)],2335:[(20,150),(60,60),(150,150),(200,60),(300,100),(430,130),(300,20),(420,75),(470,150)]},
'Collision':{2354:[(50,60),(90,150),(250,120),(330,60),(400,150),(300,150),(30,20)],2385:[(80,60),(210,60),(210,130),(300,180),(400,30),(330,75)],2451:[(20,110),(60,100),(100,140),(60,180),(300,190),(400,150),(450,110),(450,180),(375,130),(30,170),(200,190),(330,112)],2405:[(20,190),(470,190)]}}
def apply(s,ctx):
    t=ctx['take']
    for f,pts in P[t].items():
        s.frame_set(f);bpy.context.view_layer.update();c=s.camera;dg=bpy.context.evaluated_depsgraph_get()
        fr=c.data.view_frame(scene=s);m=c.matrix_world
        # order: tr, br, bl, tl
        tr,br,bl,tl=fr
        for x,y in pts:
            A=s.render.resolution_x/s.render.resolution_y;H=480/A;yy=(y-100)/H+.5
            p=tl+(tr-tl)*(x/480)+(bl-tl)*yy
            d=(m.to_3x3()@p).normalized();o=m.translation.copy();r=[]
            skip=0
            for k in range(14):
                hit,loc,n,i,ob,mw=s.ray_cast(dg,o,d)
                if not hit:break
                mt=None
                try:mt=ob.data.materials[ob.data.polygons[i].material_index].name[:26]
                except Exception:pass
                nm=ob.name
                vol=any(k2 in nm.lower() for k2 in('dust','billow','air','haze','wind over','ledge /','storm','plume','ash 4','cloud','envelope','glacier','breach • ','halo','concussion','vapour','pocket'))
                r.append('%s{%s}%s d%.1f n(%.1f,%.1f,%.1f) off%s'%(nm[:42],mt,tuple(round(v,1) for v in loc),(loc-m.translation).length,*n,tuple(round(v,1) for v in mw.translation)))
                if not vol:break
                o=loc+d*.003
            print('LR',f,(x,y),r[-1] if r else 'SKY',' via ',len(r)-1)
    for w in [s.world]:
        for n in w.node_tree.nodes:
            print('LW',n.type,n.name[:26],n.label[:30],[ (i.name[:9],tuple(round(v,2) for v in i.default_value) if hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str) else round(i.default_value,3) if isinstance(i.default_value,(int,float)) else i.default_value) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked][:6],[(round(e.position,2),tuple(round(v,2) for v in e.color[:3])) for e in n.color_ramp.elements] if n.type=='VALTORGB' else '')
        for l in w.node_tree.links:print('LX',l.from_node.name,l.from_socket.name,'>',l.to_node.name,l.to_socket.name)
    return {}
