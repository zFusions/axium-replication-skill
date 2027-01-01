"""relines.py render.png [names] : moves every traced outline by what egap.py measures, so that the drawn edge lands on the edge of the picture. Writes lines_fix.json, read by model.py."""
import sys, json, os, re, math, numpy as np
sys.argv=[sys.argv[0],sys.argv[1]]+sys.argv[2:]
import egap
from scipy.ndimage import median_filter, gaussian_filter1d as g1
L=json.load(open("lines_now.json")); names=sys.argv[2].split(",") if len(sys.argv)>2 else list(L); F=json.load(open("lines_fix.json")) if os.path.exists("lines_fix.json") else {}
for k in names:
    P=np.array(L[k],float); closed=k in ("WIN_R","WIN_F","WIND","FLAP"); Q=np.r_[P,P[:1]] if closed else P
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; ok=np.r_[True,np.diff(d)>1e-6]; Q,d=Q[ok],d[ok]; e=np.union1d(d,np.arange(0,d[-1],12)); Q=np.stack([np.interp(e,d,Q[:,i]) for i in (0,1)],1); d=e; G=egap.gaps(Q,step=4,r=7); s=np.arange(2,d[-1],4); g=np.array([v[2] for v in G]); c=np.array([v[3] for v in G]); good=(c>.93)&(np.abs(g)<5.5)
    if good.sum()<4: print(k,"nothing sure"); continue
    g=np.interp(s,s[good],g[good],period=d[-1] if closed else None); m="wrap" if closed else "nearest"; g=g1(median_filter(g,5,mode=m),1.2,mode=m)
    T=np.stack([np.interp(s+2,d,Q[:,i],period=d[-1] if closed else None)-np.interp(s-2,d,Q[:,i],period=d[-1] if closed else None) for i in (0,1)],1); T/=np.maximum(np.linalg.norm(T,axis=1),1e-9)[:,None]; N=np.stack([-T[:,1],T[:,0]],1)
    # the corners stay sharp: the vertices of the outline are moved, not resampled
    n=np.stack([np.interp(d,s,g*N[:,i],period=d[-1] if closed else None) for i in (0,1)],1); R=Q-n; F[k]=(R[:-1] if closed else R).round(3).tolist(); print(k,"moved: mean %.2f, most %.1f px, sure %d/%d"%(np.abs(g).mean(),np.abs(g).max(),good.sum(),len(g)))
json.dump(F,open("lines_fix.json","w"))
