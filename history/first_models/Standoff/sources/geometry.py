"""Topology and binding audit of each rest mesh before native modifier evaluation."""
from rig_spec import *
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
import json,sys
report=[]
for actor in ['Spider-Man','Hulk']:
    sk=Skeleton(actor);pack=np.load(OUT/(actor+'.npz'))
    for i,p in enumerate(json.loads(str(pack['manifest']))):
        v=pack[f'{i}_vertices'];f=pack[f'{i}_faces'];w=pack[f'{i}_weights']
        n=len(v)
        assert np.all(w.astype(int).sum(1)==128)
        assert all(g in sk.bones for g in p['groups'])
        edges=np.stack([f,f[:,[1,2,3,0]]],axis=2).reshape(-1,2);edges=edges[edges[:,0]!=edges[:,1]]
        idx,inv,count=np.unique(np.min(edges,axis=1).astype('int64')*n+np.max(edges,axis=1),return_inverse=True,return_counts=True)
        a,b=idx//n,idx%n
        forward=np.bincount(inv,weights=(edges[:,0]<edges[:,1]))
        boundary=int(np.sum(count==1));overused=int(np.sum(count>2));flipped=int(np.sum((count==2)&(forward!=1)))
        ncomp,labels=connected_components(csr_matrix((np.ones(len(a)),(a,b)),shape=(n,n)),directed=False)
        verts=v.astype('float64')
        origin=verts.mean(0);volumes=np.zeros(len(f))
        for j in (1,2):
            A,B,C=(verts[f[:,k]]-origin for k in (0,j,j+1))
            volumes+=np.einsum('ij,ij->i',A,np.cross(B,C))/6.
        inside_out=0 if p['solid'] else int(np.sum(np.bincount(labels[f[:,0]],weights=volumes)<-1e-11))
        rec=dict(actor=actor,mesh=p['name'],vertices=n,faces=len(f),components=int(ncomp),
                 open_edges=boundary,solidify_m=p['solid'],overused_edges=overused,opposing_normals=flipped,inward_shells=inside_out,
                 euler=n-len(idx)+len(f),rest_weights_normalized=True)
        assert not boundary or p['solid'],rec
        assert not overused and not flipped,rec
        if p['material'] in ('suit','face','skin') and n>10000:assert ncomp==1,rec
        report.append(rec)
        if inside_out or boundary or n>50000:print(rec,flush=True)
dest=ROOT/('proofs/geometry.json' if '--final' in sys.argv else 'scratch/geometry.json');dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('Audited',len(report),'meshes',sum(p['vertices'] for p in report),'rest vertices and all binding groups.')
