"""Re-form the depth of both curved eye surrounds around the fitted mask.
Projected silhouette stays a consequence of the 3-D surfaces, not a plate."""
from skin import *
def prepare():
    m=Part(S,'Mask • form');sel=(m.v[:,1]<-.062)&(m.v[:,2]>1.595)
    surf=m.v[sel].copy();surf[:,0]=abs(surf[:,0]);tree=cKDTree(surf[:,[0,2]])
    def local_y(x,z):
        p=np.stack([x,z],axis=1)
        d,ix=tree.query(p,k=14)
        dx=surf[ix][:,:,[0,2]]-p[:,None,:]
        A=np.concatenate([np.ones(dx.shape[:2]+(1,)),dx],axis=2)
        cov=np.einsum('ijk,ijl->ikl',A,A)
        b=np.einsum('ijk,ij->ik',A,surf[ix][:,:,1])
        q=np.linalg.solve(cov+np.eye(3)*1.e-10,b[...,None]).squeeze(-1)
        return q[:,0]
    out={}
    for tag in ('Eyes • deep rolled bezel','Eyes • inner stepped trim','Eyes • curved diffusion shell'):
        m=Part(S,tag);v=m.v.copy();x,y,z=v[:,0].copy(),v[:,1],v[:,2].copy();u=abs(x)
        if 'bezel' in tag:
            weight=np.tile(np.repeat([0.,0.,.0,.04,.39,.74,.97,1.0],88),2)
        elif 'trim' in tag:weight=np.full(len(v),.15)
        else:weight=np.ones(len(v))
        k=ramp(u,.069,.095)*ramp(z,1.66,1.705)
        xu=.049+(u-.049)*(1.-.105*weight)-.0021*k
        zn=1.676+(z-1.676)*(.942-.173*weight)-.0062*k+.0008*(1.-weight)
        v[:,0]=np.sign(x)*xu;v[:,2]=zn
        v[:,1]+=local_y(xu,zn)-local_y(u,z)
        out[tag]=v.astype('f')
    np.savez_compressed(ART/'gaskets.npz',**out)
if __name__=='__main__':prepare()
