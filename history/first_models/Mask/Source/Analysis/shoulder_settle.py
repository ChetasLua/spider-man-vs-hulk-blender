"""The far upper arm leaves the active gate rapidly during the dip.
Continue the measured curve rather than extrapolating a tangent along the lower boundary."""
from solve import *
from surface import ease
cache=dict(np.load('construction.npz'))
f=float(cache['focal'])
for frame,k,at in ((1981,.10,428.),(1982,.31,423.),(1983,.36,428.),(1984,.05,435.)):
 i=frame-1959;t=cache['poses'][i].copy();t[3:]=0
 for name in ('v7','v8','v9'):
  v=cache[name][i]
  xy=project(v,t,f)
  x,y=xy.T
  delta=np.clip((x-at)*k,0,17.)*ease((y-357.)/32.)*(1.-ease((y-412.)/54.))
  v[:,1]+=delta/t[2]*(1.+t[2]*v[:,2]/f)
np.savez_compressed('construction.npz',**cache)

