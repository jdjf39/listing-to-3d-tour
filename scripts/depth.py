import sys, numpy as np, torch
from PIL import Image
from transformers import pipeline
dev='mps'
jobs={'in':sys.argv[1].split(','),'out':sys.argv[2].split(',')}
for kind,names in jobs.items():
    if not names or names==['']: continue
    m='depth-anything/Depth-Anything-V2-Metric-Indoor-Large-hf' if kind=='in' else 'depth-anything/Depth-Anything-V2-Metric-Outdoor-Large-hf'
    p=pipeline('depth-estimation',model=m,device=dev)
    for n in names:
        im=Image.open(f'photos/{n}.jpg').convert('RGB')
        r=p(im)
        d=r['predicted_depth'].squeeze().float().cpu().numpy()
        d=np.array(Image.fromarray(d).resize(im.size,Image.BILINEAR))
        np.save(f'depth/{n}.npy',d.astype(np.float32))
        v=(d-d.min())/(d.max()-d.min()+1e-6)
        Image.fromarray((v*255).astype(np.uint8)).resize((640,int(640*im.height/im.width))).save(f'depth/{n}_viz.png')
        print(n,kind,round(float(d.min()),2),round(float(np.median(d)),2),round(float(d.max()),2),flush=True)
