"""S19 visor readout reconstructed as camera-relative solid type, rails and animated ticks."""
from forge import *
PIX={
'A':[14,17,17,31,17,17,17],'B':[30,17,17,30,17,17,30],'C':[15,16,16,16,16,16,15],
'D':[30,17,17,17,17,17,30],'E':[31,16,16,30,16,16,31],'F':[31,16,16,30,16,16,16],
'G':[15,16,16,23,17,17,15],'H':[17,17,17,31,17,17,17],'I':[14,4,4,4,4,4,14],
'J':[7,2,2,2,2,18,12],'K':[17,18,20,24,20,18,17],'L':[16,16,16,16,16,16,31],
'M':[17,27,21,21,17,17,17],'N':[17,25,25,21,19,19,17],'O':[14,17,17,17,17,17,14],
'P':[30,17,17,30,16,16,16],'Q':[14,17,17,17,21,18,13],'R':[30,17,17,30,20,18,17],
'S':[15,16,16,14,1,1,30],'T':[31,4,4,4,4,4,4],'U':[17,17,17,17,17,17,14],
'V':[17,17,17,17,17,10,4],'W':[17,17,17,21,21,21,10],'X':[17,17,10,4,10,17,17],
'Y':[17,17,10,4,4,4,4],'Z':[31,1,2,4,8,16,31],
'0':[14,17,19,21,25,17,14],'1':[4,12,4,4,4,4,14],'2':[14,17,1,2,4,8,31],
'3':[30,1,1,14,1,1,30],'4':[2,6,10,18,31,2,2],'5':[31,16,16,30,1,1,30],
'6':[14,16,16,30,17,17,14],'7':[31,1,2,4,4,4,4],'8':[14,17,17,14,17,17,14],
'9':[14,17,17,15,1,1,14],'.':[0,0,0,0,0,4,4],':':[0,4,4,0,4,4,0],'-':[0,0,0,31,0,0,0],
'%':[17,21,9,4,18,21,17],'/':[1,1,2,4,8,16,16],'+':[0,4,4,31,4,4,0]}
class HUD:
    def __init__(self,col,holder):
        self.q=Forge();self.col=col;self.holder=holder
    def rect(self,x,y,w,h,m,z=0):
        self.q.box((x+w*.5-355,323-y-h*.5,z),(w,h,.013),m)
    def stroke(self,x1,y1,x2,y2,t,m,z=.128):
        dx=x2-x1;dy=y1-y2
        self.q.box(((x1+x2)*.5-355,323.-.5*(y1+y2),z),(sqrt(dx**2+dy**2),t,.012),m,R(z=math.degrees(math.atan2(dy,dx))))
    def box(self,x,y,w,h,m,t=.77):
        self.rect(x,y,w,t,m);self.rect(x,y+h,w,t,m)
        self.rect(x,y,t,h,m);self.rect(x+w,y,t,h+t,m)
    def type(self,x,y,t,h,col,width=None,z=.083):
        sy=h/7.
        sx=(width/(6*len(t)-1)) if width else sy*.831
        for ch in t:
            for i,row in enumerate(PIX.get(ch,())):
                bits=format(row,'05b')+'0'
                start=None
                for j,v in enumerate(bits):
                    if v=='1' and start is None:start=j
                    if v=='0' and start is not None:
                        self.rect(x+start*sx,y+i*sy,sx*(j-start)*1.003,sy*1.014,col,z)
                        start=None
            x+=sx*6
    def bake(self,name,first=1075,last=1119):
        o=self.q.bake('VISOR | '+name,self.col,self.holder,0,recalc=False)
        o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False;o.visible_transmission=False
        for f,b in [(first-1,True),(first,False),(last,False),(last+1,True)]:
            o.hide_render=b;o.keyframe_insert(data_path='hide_render',frame=f)
            o.hide_viewport=b;o.keyframe_insert(data_path='hide_viewport',frame=f)
        return o
def drawings(scene,cam,track,fx):
    c=col('06  /  Visor  •  native segments',scene.collection)
    s=.154
    locked=empty('HUD | Object tracking',c,cam,(0,0,-fx*s),size=4)
    fixed=empty('HUD | Lens markings',c,cam,(0,0,-fx*s),size=4)
    for ob in [locked,fixed]:ob.scale=(s,)*3
    fixed.location=((355.-480.)*MM*s,(270.-323.)*MM*s,-fx*MM*s)
    for j,(x,y) in enumerate(track):
        locked.location=((x-480.)*MM*s,(270.-y)*MM*s,-fx*MM*s)
        locked.keyframe_insert(data_path='location',frame=1075+j)
    aov=scene.view_layers[0].aovs.add();aov.name='Amber lens';aov.type='COLOR'
    def led(name,col,power):
        ma=material('Visor | '+name,(.001,.001,.001),0,.79,glow=(col,power))
        if hasattr(ma.cycles,'emission_sampling'):ma.cycles.emission_sampling='NONE'
        if col[0]>.6:
            m=ma.node_tree.nodes.new('ShaderNodeOutputAOV');m.aov_name='Amber lens';m.location=(88,-774)
            m.inputs['Color'].default_value=(*[v*power for v in col],1.)
        return ma
    amber=led('tracking',(.99,.418,.101),3.54)
    trace=led('wire',(.927,.304,.064),1.82)
    gold=led('display',(.996,.462,.121),4.16)
    dim=led('marker',(.811,.354,.095),1.13)
    white=led('reticle',(.317,.48,.496),1.218)
    black=led('ink',(.004,.005,.006),.4)
    hot=led('filament',(1.,.342,.053),11.27)
    # The early camera search opens small partial rectangles, not the full bracket.
    for j,(first,last,bounds) in enumerate([(1079,1080,[(224,283,94,121),(306,265,22,43)]),
            (1081,1082,[(215,286,156,91),(302,259,37,53)]),
            (1083,1085,[(264,335,150,59),(381,298,49,49)]),
            (1086,1087,[(381,298,49,49)])]):
        h=HUD(c,locked)
        for x,y,w,hg in bounds:h.box(x,y,w,hg,dim,.811)
        h.bake('Search %d'%j,first,last)
    h=HUD(c,locked)
    h.box(184,220,324,226,trace,.86);h.box(182.6,218.85,326.9,228.2,dim,.327)
    for x,dx in [(184,1),(508,-1)]:
        for y,dy in [(220,1),(446,-1)]:
            h.rect(min(x,x+dx*15),y-.33,15,1.32,amber,.041)
            h.rect(x-.326,min(y,y+dy*14),1.311,14,amber,.041)
            h.rect(x+dx*4-1.18,y+dy*4-1.18,2.36,2.36,gold,.049)
    for y in range(226,441,8):
        h.rect(504.8,y,2.23,.456,amber,.073)
        h.rect(185.6,y,1.08,.534,amber,.073)
    h.type(189,226,'ID/CONTACT/ 0X981',3.,amber,49)
    h.type(434,438,'21  SCAN',3.1,amber,35)
    h.type(490,229,'///',3.32,amber,12)
    h.rect(219,219.88,157,.741,amber,.023)
    h.rect(226,445.87,149,.78,amber,.023)
    h.rect(241,219.42,74,.551,hot,.045)
    h.rect(250,445.4,69,.604,hot,.044)
    h.rect(207,251,5.4,1.11,gold,.064);h.rect(207,251,1.12,5.3,gold,.064)
    h.rect(482,401,5.3,.72,amber,.081);h.rect(487,397,.731,4.71,amber,.081)
    h.bake('Target bracket',1088)
    # Amber dot matrix crosses the mechanism as the system acquires it.
    for j,x0 in enumerate([224,294,366,430]):
        h=HUD(c,locked)
        for k in range(23):
            for m in range(52):
                x=x0+k*3.05;y=245+m*3.12
                if ((x-353)/133)**2+((y-328)/84)**2<1.:
                    h.rect(x,y,.428,.428,dim,.021)
        h.bake('Sub-pixel scan '+str(j),1089+j,1093+j)
    for j,(x,y) in enumerate([(246,373),(313,384),(351,377),(366,370),(415,270),(450,302),(455,326),(473,302)]):
        h=HUD(c,locked);h.box(x-2.7,y-2.54,4.72,4.78,gold,.832)
        h.bake('Read head '+str(j),1090+j//3,1097+j%5)
    h=HUD(c,locked)
    h.type(528,229,'DEVICE///',4.09,amber,25.)
    h.type(528,243,'ENERGIZED',5.56,gold,35.8)
    h.type(528,251,'CONTACT WEAPON',5.91,gold,56.)
    h.type(528,260,'GAUNTLET X',12.74,gold,88.)
    h.type(528,279,'ENERGY SOURCE///////',3.28,dim,48.)
    h.type(528,288,'UNKNOWN',3.24,dim,23.8)
    h.bake('Gauntlet X',1087)
    h=HUD(c,locked)
    h.type(528,300,'LOADING DATA...',5.56,gold,56.)
    h.type(528,311,'032%',7.32,gold,26.25)
    h.bake('Data acquisition',1087)
    h=HUD(c,locked)
    h.box(559,311,103,7.43,trace,.459)
    h.bake('Progress / track',1090)
    h=HUD(c,locked)
    h.box(542,348,108.6,49,trace,.69)
    h.bake('Power / outline',1091)
    for j,(left,right) in enumerate([('OUTPUT','1.138 GW'),('CHARGE TIME','0.2187 SEC'),('MAX PEAK','0.66 SEC')]):
        h=HUD(c,locked)
        y=356+12.1*j
        h.type(550,y,left,5.7,amber,4.02*len(left))
        h.rect(599,y-1,3.74*len(right)+3.52,7.13,amber,.027)
        h.type(601,y,right,5.2,black,3.6*len(right),.135)
        h.bake('Power field '+str(j),1092+2*j)
    for j,(f,last,n) in enumerate([(1091,1091,6),(1092,1092,13),(1093,1093,22),(1094,1119,32)]):
        h=HUD(c,locked)
        for i in range(n):
            h.rect(559+i*3.22,311,3.145,7.43,gold,.059)
        h.bake('Progress / fill %d'%j,f,last)
    for f,last,stamp in [(1075,1086,'55'),(1087,1110,'54'),(1111,1119,'53')]:
        h=HUD(c,fixed)
        h.type(56,235,'DETONATION IN',3.51,amber,38.)
        h.rect(57,242,77.5,18.5,amber)
        h.type(62,246,'00:01:'+stamp,10.4,black,66.1)
        h.bake('Countdown  /  '+stamp,f,last)
    h=HUD(c,fixed)
    h.rect(65,104,53,31,black)
    h.type(69,107,'WIFI NET',4.8,white,25.)
    h.type(69,115,'CHANNEL 35-2',3.36,white,36.9)
    h.type(69,125,'TAC CAM - G2',3.18,white,34.)
    for j in range(10):h.rect(72+4*j,132,2.,.786,white,.141)
    h.type(872,103,'+ REC',4.3,black,19.)
    h.box(837,120,62,89,black,1.13)
    h.rect(837,120,55,22,black)
    h.type(841,124,'LOCATION',4.25,white,29.)
    h.type(841,131,'MANHATTAN',2.95,white,23.6)
    h.type(841,137,'NEW YORK',2.86,white,21.6)
    h.stroke(873,124,887,134,.64,white)
    h.stroke(887,124,873,134,.64,white)
    for slope in [-1,1]:
        for j in range(-10,11):
            b=j*5.72
            x0=max(-27.,-27.-b);x1=min(27.,27.-b)
            if x1<=x0:continue
            h.stroke(866+x0*slope,176+x0+b,866+x1*slope,176+x1+b,.333 if j%3 else .688,white)
    h.rect(863,173,6.12,5.99,black,.149);h.rect(865,175,2.01,2.01,white,.182)
    h.rect(887,226,15,8,black);h.type(890,228,'FX',3.9,white,7.3)
    h.rect(886,288,17,7,black);h.type(888,290,'AFC',3.46,white,11.8)
    h.rect(838,314,57,21,black)
    h.type(841,317,'WEB SYS. 2.0',4.41,white,32.6)
    h.type(841,323,'POLYMER 36.4',3.11,white,36.7)
    h.type(841,329,'V. 11-2.1X',3.37,white,29.3)
    for j in range(9):
        h.rect(880,318+j*1.54,10.57,.584,white,.076)
        h.rect(879+j*1.54,318,.67,11.3,white,.091)
    h.rect(898,313,2.4,109,black)
    for y,width,txt in [(353,105.,'RGT 75%'),(397,101.,'LFT 72%')]:
        h.rect(782,y,width,2.71,black)
        h.rect(789,y+6,width-7.,2.87,black)
        h.type(774,y-8,txt,4.7,black,27.)
        h.rect(755,y+4,20,.814,black)
    h.stroke(63,452,243,445,1.72,black)
    for x,txt in [(64,'2X'),(91,'16:9'),(118,'RAW')]:
        h.rect(x,82,16.,6.89,black);h.type(x+2,83.5,txt,3.53,white,10.)
    h.bake('Fixed field markings')
