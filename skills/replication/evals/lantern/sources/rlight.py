"""Light pictures for Roblox: the metal from the picture without glass, the glass from its own light alone. After round.py --final."""
import json,os,shutil,subprocess,sys,numpy as np
S=os.environ["SKILL_SCRIPTS"]; sys.path.insert(0,S); from round import blender; B=blender()      # SKILL_SCRIPTS: the scripts folder of the skill
from PIL import Image
lin=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); srgb=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.clip(v,1e-9,None)**(1/2.4)-.055)
im=lambda p:lin(np.asarray(Image.open(p).convert("RGB"),float)/255); p=im("lantern.png"); H,W=p.shape[:2]; r=np.clip(p-im("gB.png").reshape(H,2,W,2,3).mean((1,3)),0,None)/.82; K=1.; Image.fromarray((np.clip(srgb(r*K),0,1)*255).astype("u1")).save("g_light.png")
run=lambda *a: print(subprocess.run([sys.executable,S+"/roblox_light.py",*a],capture_output=True,text=True).stdout.strip()[-300:])
"glass" in sys.argv or run("outc/model.glb","camera.json","scene.json","lantern_clear.png","rl_m","ignore=others.png"); run("out/model.glb","camera.json","scene.json","g_light.png","rl_g","ignore=notglass.png")
M=json.load(open("rl_m/masks.json")); g=json.load(open("rl_g/masks.json"))["Globe"]; g.pop("colour",None); g["strength"]=round(g["strength"]/K,4); M["Globe"]=g; shutil.rmtree("out/light",ignore_errors=True); os.makedirs("out/light"); [shutil.copy("rl_m/"+q["file"],"out/light/") for q in M.values() if q is not g]; shutil.copy("rl_g/"+g["file"],"out/light/"); shutil.copy("rl_m/preview.png","out/light/"); [shutil.copy("rl_m/"+q["colour"],"out/light/") for q in M.values() if "colour" in q and q is not g]
json.dump(M,open("out/light/masks.json","w"),indent=1); print(len(M),"parts, glass",g)
