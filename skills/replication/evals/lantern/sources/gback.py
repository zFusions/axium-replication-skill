"""The far side of the glass gets the sparkle of the side that is seen: half a turn round, without what was behind it. python gback.py layer|png"""
import json,sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, label, find_objects, binary_dilation as grow
def back(V,y0,y1,x0,x1):      # rows: angle, first row = top of the flipped picture; columns: height
    N=len(V); k=N/1024; y0,y1,x0,x1=[int(v*k) for v in (y0,y1,x0,x1)]; m=np.zeros((N,N),"f"); m[y0:y1,x0:x1]=1; low=lambda a,s: np.stack([gf(a[...,c]*m,(s,s))/np.maximum(gf(m,(s,s)),1e-3) for c in range(a.shape[2])],-1)
    top=np.quantile(V[y0:y1,x0:x1],.995); F=np.minimum(V,top*1.5); L=low(F,26*k); fine=low(F,5*k); s=np.clip(F-1.5*fine,0,None).min(-1,keepdims=True)*m[...,None]; lab,_=label(s[...,0]>.02*top,np.ones((3,3))); box=find_objects(lab); long=np.array([False]+[max(b[0].stop-b[0].start,b[1].stop-b[1].start)>15*k for b in box]); s=s*(~grow(long[lab],np.ones((3,3)),3))[...,None]; s[y1-int(12*k):]=0; s[:y0+int(12*k)]=0; tint=L/np.maximum(L.mean(-1,keepdims=True),1e-6); B=L*.8+s*1.3*tint; far=np.maximum(np.maximum(y0-np.arange(N),np.arange(N)-y1),0)
    dark=np.quantile(L[y0:y1,x0:x1],.35); s[:,:int(60*k)]=0; q=np.clip(L.mean(-1),dark,dark*4)/np.maximum(L.mean(-1),1e-6); B=np.where((s>0),B,L*.8)*np.where(q[...,None]<1,q[...,None],1)+np.where(q[...,None]>1,(dark-L.mean(-1))[...,None]*.8,0); B=np.roll(B,N//2,0)
    g=np.zeros(N,"f"); g[y0+N//2-N:]=0; r=np.roll(m[:,(x0+x1)//2],N//2); r=gf(r,12*k)[:,None,None]; flat=np.broadcast_to(np.median(L[y0:y1,x0:x1],(0,1))*.8,V.shape); B=B*r+flat*(1-r); w=np.clip(far/(22*k),0,1)[:,None,None]; O=V.copy(); X=slice(0,int(500*k)); O[:,X]=(V*(1-w)+B*w)[:,X]; return O
if __name__=="__main__":
    if sys.argv[1]=="layer":
        z=dict(np.load("lift/light.npz")); z.setdefault("front_glass",z["layer_glass"]); V=z["front_glass"].astype("f"); V=V if len(V)==1024 else V; O=back(V[::-1],345,785,32,450)[::-1]; z["layer_glass"]=O.astype("f2"); np.savez_compressed("lift/light.npz",**{k:v for k,v in z.items()}); s=O[::-1]*.05
    else:
        g=json.load(open("out/light/masks.json"))["Globe"]; f="out/light/"+g["file"]; a=np.asarray(Image.open("rl_g/"+g["file"]).convert("L"),"f")/255; s=back(a[...,None],350,740,32,450); s=np.clip(s,0,1); s[:,int(len(s)*.488):]*=.25; Image.fromarray((s[...,0]*255+.5).astype("u1")).save(f)
    s=np.repeat(s,3,2) if s.shape[2]==1 else s; Image.fromarray((np.clip(s,0,1)**.45*255).astype("u1")).resize((1024,1024)).save(f"lg_{sys.argv[1]}.png")
