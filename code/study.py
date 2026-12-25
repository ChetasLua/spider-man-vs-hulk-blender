from measure import *
for n in [3136,3143,3165,3184,3272,3294,3315,3345]:
    i=n-1; dst=Path('review')/('Study_%s.jpg'%n)
    cmd=[FF,'-nostdin','-loglevel','error','-threads','5','-ss',str(float((i-.02)*1001/24000)),'-i',str(WORK/'Original.mp4'),'-map','0:v:0','-an','-sn','-filter_threads','2','-frames:v','1','-vf','crop=3840:1600:0:280,scale=1440:600:flags=area:in_color_matrix=bt709:out_range=full','-f','rawvideo','-pix_fmt','bgr24','-']
    x=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(600,1440,3)
    mini=cv.resize(x,(480,200),interpolation=cv.INTER_AREA)
    j=min(range(i-2,i+3),key=lambda j:cv.absdiff(mini,index('Original')[j]).mean())
    print('CHECK',n,j+1,round(cv.absdiff(mini,index('Original')[j]).mean(),2),flush=True)
    assert cv.imwrite(str(dst),x,[cv.IMWRITE_JPEG_QUALITY,96])
