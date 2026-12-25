from measure import index,cv,np
f=index('Original')
seq=[1170,1174,1182,1186,1194,1198,1206,1209,1212,1218,1222,1234,1250,1263,1275,1288,1297,1306,1315,1325,1333,1336,1342,1349,1351,1357,1359,1365,1368,1377,1379,1383,1385,1389]
for n,i in enumerate(range(0,len(seq),10),1):
    v=np.full((1135,990,3),14,'uint8')
    for j,k in enumerate(seq[i:i+10]):
        x=10+490*(j%2);y=8+(j//2)*225
        v[y:y+200,x:x+480]=f[k-1]
        cv.putText(v,'F%04d'%k,(x,y+216),cv.FONT_HERSHEY_DUPLEX,.43,(192,220,245),1,cv.LINE_AA)
    assert cv.imwrite('review/ThroughGlass_%02d.jpg'%n,v,[cv.IMWRITE_JPEG_QUALITY,94])
