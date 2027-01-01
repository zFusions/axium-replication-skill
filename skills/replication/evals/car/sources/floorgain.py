"""floorgain.py render.png [k] : corrects the brightness of the ground, seen from above, from what is still seen of it. Sun and shadow are filled apart, or the correction of the shadow makes a bright rim around it. render "0" 45 last.png: only refills. Written to floor_gain.npy, box in scene.json. k: levels per unit of log brightness."""
import sys, json, os, numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as gf
C=json.load(open("camera.json")); R=np.array(C["R"]); e=np.array(C["eye"]); f=C["focal_px"]; K=float(sys.argv[2]) if len(sys.argv)>2 else 45
A,B=[np.asarray(Image.open(n).convert("RGB")).astype(float) for n in ("image.png",sys.argv[1] if sys.argv[1]!="0" else sys.argv[3])]
def car():      # everything that hides the ground, from the model and its setting, three pixels wider
    from PIL import ImageDraw, ImageFilter; I=Image.new("L",(1280,860))
    D_=ImageDraw.Draw(I)
    for g in ("out/model.glb","setting/model.glb"):
        s=open(g,"rb").read(); n=int.from_bytes(s[12:16],"little"); J=json.loads(s[20:20+n]); B_=s[28+n:]
        def acc(i): a=J["accessors"][i]; v=J["bufferViews"][a["bufferView"]]; t={5126:"f4",5123:"u2",5125:"u4",5121:"u1"}[a["componentType"]]; k={"SCALAR":1,"VEC3":3}[a["type"]]; return np.frombuffer(B_,"<"+t,a["count"]*k,v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,k)
        def mat(o):
            M=np.eye(4); x,y,z,w=o.get("rotation",[0,0,0,1]); M[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(o.get("scale",[1,1,1])); M[:3,3]=o.get("translation",[0,0,0]); return M
        def walk(i,M):
            o=J["nodes"][i]; M=M@mat(o)
            for p in J["meshes"][o["mesh"]]["primitives"] if "mesh" in o else ():
                v=acc(p["attributes"]["POSITION"])@M[:3,:3].T+M[:3,3]; v=(np.stack([v[:,0],-v[:,2],v[:,1]],1)-e)@R.T; z=np.maximum(v[:,2],.1); u=np.stack([v[:,0]/z*f+640,v[:,1]/z*f+430],1)
                for t in acc(p["indices"]).ravel().reshape(-1,3): D_.polygon([tuple(q) for q in u[t].tolist()],fill=255)
            for c in o.get("children",[]): walk(c,M)
        for r in J["scenes"][0]["nodes"]: walk(r,np.eye(4))
    return np.asarray(I.filter(ImageFilter.MaxFilter(7)))>0
BX=[-16,-5,7,7]; q=.02; W,H=int((BX[2]-BX[0])/q),int((BX[3]-BX[1])/q); S=np.zeros((H,W,3)); N=np.zeros((H,W)); top=np.zeros((H,W)); CAR=car(); zero=sys.argv[1]=="0"
y,x=np.mgrid[356:857,4:1276]; y,x=y.ravel(),x.ravel(); d=np.stack([(x-640)/f,(y-430)/f,np.ones(len(x))],1)@R; ok=(d[:,2]<-.05)&~CAR[y,x]; y,x,d=y[ok],x[ok],d[ok]; p=e-e[2]/d[:,2:]*d; ok=(p[:,0]>BX[0])&(p[:,0]<BX[2])&(p[:,1]>BX[1])&(p[:,1]<6.4); y,x,p=y[ok],x[ok],p[ok]
i,j=((p[:,1]-BX[1])/q).astype(int),((p[:,0]-BX[0])/q).astype(int); np.maximum.at(top,(i,j),B[y,x].mean(1)); from scipy.ndimage import uniform_filter as uf, maximum_filter as mx, minimum_filter as mn, zoom
sm=lambda I: uf(I,(5,5,1)); a,b=sm(A)[y,x],sm(B)[y,x]; sd=lambda I: np.sqrt(np.clip(sm(I*I)-sm(I)**2,0,None)).max(2)[y,x]; m,n=a.mean(1),b.mean(1); lit=(m>100)&(n>100); dark=(m<90)&(n<90)&(x>240)&(x<1090)&(p[:,1]<1.6); ok=(sd(A)<3.5)&(sd(B)<3.5)&(np.ptp(a,1)<14)&(lit|dark)
v=(b-a)*(K/np.minimum(K,np.maximum(9,.5*n)))[:,None]; print("ground: mean gap %.2f, 90%% under %.1f levels, shadow %.2f"%(np.abs((b-a)[ok]).mean(),np.quantile(np.abs((b-a)[ok]),.9),np.abs((b-a)[ok&dark]).mean())); np.add.at(S,(i[ok],j[ok]),v[ok]*(0 if zero else 1)); np.add.at(N,(i[ok],j[ok]),1)
g=np.load("floor_gain.npy"); g=g if g.shape==(H,W,3) else np.stack([zoom(g[...,c],(H/g.shape[0],W/g.shape[1]),order=1) for c in range(3)],2); SEEN=N>0; g=np.where(SEEN[...,None],g*np.exp(-S/np.maximum(N,1)[...,None]/K),g); shade=(top>0)&(top<85); shade=mn(mx(shade,3),5)      # the rim of the shadow counts as sunny ground
def fill(M,lo,hi):
    M=M.astype(float); V=np.log(np.clip(g,lo,hi))*M[...,None]; acc=np.zeros(g.shape); ww=np.zeros(g.shape[:2]+(1,))
    for s_ in (1,3,8,24,80,240):
        r=max(1,int(s_//4)); h,w=H//r,W//r; bl=lambda I: I[:h*r,:w*r].reshape(h,r,w,r,-1).mean((1,3)); n_=gf(bl(M[...,None]),(s_/r,s_/r,0)); v_=gf(bl(V),(s_/r,s_/r,0))/np.maximum(n_,1e-9); w_=np.clip(n_/.08,0,1)
        up=lambda I: np.stack([zoom(I[...,c],(H/h,W/w),order=1) for c in range(I.shape[2])],2) if r>1 else I
        v_,w_=up(v_),up(w_); acc+=v_*w_*(1-ww); ww=ww+w_*(1-ww)
    return np.exp(acc/np.maximum(ww,1e-9))
D_=np.zeros((H,W),bool); D_[i[ok&dark],j[ok&dark]]=1; L_=SEEN&~D_; sun,sh=fill(L_,.5,2.),fill(D_,.5,1.9); w=gf(shade.astype(float),.7)[...,None]; g=sun*(1-w)+sh*w; np.save("floor_gain.npy",g.astype("f")); J=json.load(open("scene.json")); J["floor"]["gain"]={"file":"floor_gain.npy","box":BX}; json.dump(J,open("scene.json","w"),indent=1); print("gain",g.min().round(2),g.max().round(2))
from PIL import Image as I_; I_.fromarray(np.clip(g[::-1]*110,0,255).astype("u1")).save("floor_gain.png")
