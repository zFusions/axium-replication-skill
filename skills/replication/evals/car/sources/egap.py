"""egap.py render.png : for every traced outline, how far the edge of the render is from the edge of the picture, along the outline. Positive: the render edge lies on the right of the direction of travel."""
import sys, re, json, math, numpy as np; from PIL import Image; from scipy.ndimage import map_coordinates as mc
A,B=[np.asarray(Image.open(n).convert("RGB")).astype(float) for n in ("image.png",sys.argv[1])]
def samp(I,p): return np.stack([mc(I[...,k],[p[...,1]-.5,p[...,0]-.5],order=1,mode="nearest") for k in range(3)],-1)
def gaps(L,step=9,r=8):
    L=np.array(L,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(L,axis=0).T))]; s=np.arange(step/2,d[-1],step); P=np.stack([np.interp(s,d,L[:,k]) for k in (0,1)],1); T=np.stack([np.interp(s+2,d,L[:,k])-np.interp(s-2,d,L[:,k]) for k in (0,1)],1); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.stack([-T[:,1],T[:,0]],1); t=np.arange(-r,r+.01,.25); out=[]
    for p,n,tt in zip(P,N,T):
        g=[]
        for I in (A,B):
            c=np.mean([samp(I,p+tt*q+np.outer(t,n)) for q in (-2,-1,0,1,2)],0); g.append(np.linalg.norm(c[4:]-c[:-4],axis=1)*np.exp(-(t[2:-2]/6)**2))
        a,b=g; best=None
        for sh in np.arange(-24,25):      # shift that lines up the two edge profiles
            u=np.roll(b,-sh); v=(a*u).sum()/np.sqrt((a*a).sum()*(u*u).sum()+1e-9); best=max(best or (-1,0),(v,sh))
        out.append((*p.round(0).astype(int),round(best[1]*.25,2),round(best[0],2)))
    return out
if __name__=="__main__":
    src=open("model.py",encoding="utf8").read(); ns=dict(np=np,math=math); exec(re.search(r"def round_poly.*?(?=\ndef )",open("tools/kit.py",encoding="utf8").read()+"\ndef ",re.S).group(0) if "def round_poly" in open("tools/kit.py",encoding="utf8").read() else "",ns)
    want=json.loads(sys.argv[2])
    for k,L in want.items(): print(k," ".join(f"({x},{y}){g:+.1f}{'' if c>.9 else '?'}" for x,y,g,c in gaps(L)))
