"""Metal that a few lamps cannot light like the picture: the factor only goes down to it, what is missing is laid on as coloured light. python shade.py"""
import os,sys,json,subprocess,numpy as np
S=os.environ["SKILL_SCRIPTS"]; sys.path.insert(0,S); from round import blender; B=blender()      # SKILL_SCRIPTS: the scripts folder of the skill
os.environ.update(LIGHT_ROOM="2",LIGHT_RAW="1"); import exact
from PIL import Image
from scipy.ndimage import distance_transform_edt as near, binary_dilation as grow
lin=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); im=lambda p:lin(np.asarray(Image.open(p).convert("RGB"),float)/255).astype("f"); cam=json.load(open("camera.json"))
ref=im("lantern_clear.png"); H,W=ref.shape[:2]; ig=np.asarray(Image.open("others.png").convert("L").resize((W,H)))>77; sr=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.clip(v,1e-9,None)**(1/2.4)-.055)*255
def shot(z,n,s=32):
    np.savez_compressed("lift/light.npz",**z); r=subprocess.run([sys.executable,S+"/calm.py","--",B,"-b","--factory-startup","--python-exit-code","1","-P",S+"/scene.py","--","outc/model.glb","camera.json","scene_m.json",f"outc/{n}.png","times=2",f"samples={s}"],capture_output=True,text=True,errors="replace"); assert not r.returncode,r.stdout[-900:]+r.stderr[-900:]
    a=im(f"outc/{n}.png"); b=a.reshape(H,2,W,2,3).mean((1,3)); e=np.abs(sr(b)-sr(ref)).max(2); m=(np.abs(sr(ref)-sr(ref[5,5])).max(2)>20)&~ig; print(n,"error",e[m].mean().round(2),"over 25:",int((e[m]>25).sum()),flush=True); return a,b
z=dict(np.load("lift/light_metal.npz")); z={k:v.astype("f") for k,v in z.items() if k.startswith("layer_")}
if "resume" in sys.argv: a=im("outc/s3.png"); b=a.reshape(H,2,W,2,3).mean((1,3))
else:
    for k,v in list(z.items()): g=np.log(np.clip(v,.01,6)); y=g.mean(-1,keepdims=True); z[k]=np.exp(y+np.clip(g-y,-.4,.4))
    for i in (1,2):
        a,b=shot(z,f"s{i}"); q=np.clip((ref+.002)/(b+.002),.02,1).min(-1); q=q.repeat(2,0).repeat(2,1)[...,None]; low=(a*q).reshape(H,2,W,2,3).mean((1,3)); L,seen,*_=exact.solve("outc/model.glb",cam,low.astype("f"),a,{k:v for k,v in z.items() if k.startswith("layer_")},ig,glint=None); z={k:v.astype("f") for k,v in L.items() if k.startswith("layer_")}
    a,b=shot(z,"s3")
add={k:np.zeros(v.shape,"f") for k,v in z.items()}; C=.1
for i in (1,2):
    miss=np.clip(ref-b,0,None); bg=np.abs(sr(ref)-sr(ref[5,5])).max(2)<6; miss[grow(bg,np.ones((3,3)),2)|ig]=0
    L,seen,*_=exact.solve("outc/model.glb",cam,(miss*4).astype("f"),np.full((H*2,W*2,3),C,"f"),{k:np.ones(v.shape,"f") for k,v in z.items()},ig,glint=None)
    for k in z:
        v=L[k].astype("f")*C/4-.0006; v=np.clip(v,0,None); s=seen[k]; d=near(~s) if s.any() else np.full(s.shape,99.); v*=np.exp(-(np.maximum(d-1,0)/(s.shape[0]/170))**2)[...,None]; f=v.shape[0]//add[k].shape[0]; add[k]=(add[k].repeat(f,0).repeat(f,1) if f>1 else add[k])[:v.shape[0],:v.shape[1]]+v
    a,b=shot({**z,**{"shine"+k[5:]:v.astype("f2") for k,v in add.items()}},f"s{3+i}")
import shutil; shutil.copy("lift/light.npz","lift/light_metal.npz"); print("SHADE DONE")
