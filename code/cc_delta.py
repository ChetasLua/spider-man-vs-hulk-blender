"""cc_delta.py make OLD NEW OUT | patch OLD DELTA NEWOUT : small patch between two films that differ in one stretch (sha checked)."""
import sys,struct,hashlib,json,zlib
def boxes(b):
    i=0;r={}
    while i<len(b):
        n,t=struct.unpack('>I4s',b[i:i+8]);h=8
        if n==1:n=struct.unpack('>Q',b[i+8:i+16])[0];h=16
        if n==0:n=len(b)-i
        r[t.decode('latin')]=(i,h,n);i+=n
    return r
def common(a,b,rev=False):
    m=min(len(a),len(b));lo=0;S=1<<20
    while lo<m:
        k=min(S,m-lo)
        x,y=(a[len(a)-lo-k:len(a)-lo],b[len(b)-lo-k:len(b)-lo]) if rev else (a[lo:lo+k],b[lo:lo+k])
        if x!=y:
            if S==1:break
            S=max(1,S//16);continue
        lo+=k
    return lo
if sys.argv[1]=='make':
    A,B=open(sys.argv[2],'rb').read(),open(sys.argv[3],'rb').read();a,b=boxes(A)['mdat'],boxes(B)['mdat'];sa,sb=a[0]+a[1],b[0]+b[1];ma,mb=memoryview(A)[sa:a[0]+a[2]],memoryview(B)[sb:b[0]+b[2]]
    p=common(ma,mb);s=min(common(ma,mb,True),min(len(ma),len(mb))-p)
    head=B[:sb];mid=bytes(mb[p:len(mb)-s]);tail=B[b[0]+b[2]:]
    j=json.dumps(dict(sa=sa,ea=a[0]+a[2],p=p,s=s,head=len(head),mid=len(mid),tail=len(tail),sha=hashlib.sha256(B).hexdigest())).encode()
    open(sys.argv[4],'wb').write(struct.pack('>I',len(j))+j+head+mid+tail);print('DELTA',len(head),len(mid),len(tail),'of',len(B))
else:
    A,d=open(sys.argv[2],'rb').read(),open(sys.argv[3],'rb').read();n=struct.unpack('>I',d[:4])[0];j=json.loads(d[4:4+n]);x=d[4+n:];h,m=j['head'],j['mid']
    out=x[:h]+A[j['sa']:j['sa']+j['p']]+x[h:h+m]+A[j['ea']-j['s']:j['ea']]+x[h+m:]
    assert hashlib.sha256(out).hexdigest()==j['sha'],'sha mismatch';open(sys.argv[4],'wb').write(out);print('PATCHED',len(out))
