"""The light of the glass itself: photo - what comes through. python glass.py [rounds]"""
import json,os,subprocess,sys,numpy as np
S=os.environ["SKILL_SCRIPTS"]; sys.path.insert(0,S); from round import blender; B=blender()      # SKILL_SCRIPTS: the scripts folder of the skill
from PIL import Image
G=6.
lin=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); srgb=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.clip(v,1e-9,None)**(1/2.4)-.055); im=lambda p:lin(np.asarray(Image.open(p).convert("RGB"),float)/255); sv=lambda a,p:Image.fromarray((np.clip(srgb(a),0,1)*255+.5).astype("u1")).save(p)
def run(*c):
    r=subprocess.run(list(c),capture_output=True,text=True,errors="replace")
    if r.returncode: sys.exit((r.stdout+r.stderr)[-1500:])
    return r.stdout
Z=json.load(open("scene.json"))
def scene(light,out,t=2,n=32):
    z=dict(Z,light_layer=light,glow_only=["Globe"]); json.dump(z,open("scene_g.json","w")); run(sys.executable,S+"/calm.py","--",B,"-b","--factory-startup","--python-exit-code","1","-P",S+"/scene.py","--","out/model.glb","camera.json","scene_g.json",out,f"times={t}",f"samples={n}")
D=dict(np.load("lift/light_metal.npz")); D={k:v for k,v in D.items() if "glass" not in k}
one=np.ones((1024,1024,3),"f2"); np.savez("lift/light_zero.npz",**D,layer_glass=one*0); np.savez_compressed("lift/light.npz",**D,layer_glass=one)
ref=im("lantern.png"); H,W=ref.shape[:2]; a=np.asarray(Image.open("ids1.png")); j=json.load(open("ids1.json")); c=[k for k,v in j.items() if v=="Globe"][0]; g=(a==[int(v) for v in c.split(",")]).all(2); Image.fromarray((~g*255).astype("u1")).save("notglass.png")
"keep" in sys.argv or scene("lift/light_zero.npz","gB.png"); b=im("gB.png"); b1=b.reshape(H,2,W,2,3).mean((1,3)); sv(np.clip(ref-b1,0,None)*G,"g_ref.png")
print("behind",b1[g].mean(0).round(4),"photo",ref[g].mean(0).round(4))
sys.path.insert(0,S); os.environ.update(LIGHT_ROOM="2",LIGHT_RAW="1"); import exact; cam=json.load(open("camera.json"))
from scipy.ndimage import binary_dilation as grow
bg=np.abs(srgb(ref)-srgb(ref[5,5])).max(2)<.024; ig=~g|grow(bg,np.ones((3,3))); own=np.full((H*2,W*2,3),.05*.82,"f"); X={"layer_glass":one.astype("f")}
def fit(b_): L,seen,e0,e1,bad=exact.solve("out/model.glb",cam,np.clip(ref-b_,0,None).astype("f"),own,X,ig,glint=None); print("glass",e0.mean().round(1),"->",e1.mean().round(1),bad,flush=True); return L["layer_glass"],seen["layer_glass"]
V,seen=fit(b1); np.savez("lift/light_in.npz",**D,layer_glass=np.where(seen[...,None],0,V*.25).astype("f2"))      # first what the inner skin and the far side add through the front one
scene("lift/light_in.npz","gI.png"); V2,s2=fit(im("gI.png").reshape(H,2,W,2,3).mean((1,3))); V=np.where(s2[...,None],V2,V*.25)
np.savez_compressed("lift/light.npz",layer_glass=V.astype("f2"),**D)
scene("lift/light.npz","gF.png",2,48)
f=im("gF.png").reshape(H,2,W,2,3).mean((1,3)); q=np.abs(srgb(f)-srgb(ref)).max(2)*255; print("on the render: glass",q[g].mean().round(2),"whole",q.mean().round(2))
