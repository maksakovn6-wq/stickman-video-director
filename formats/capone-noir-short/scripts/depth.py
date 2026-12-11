"""Depth maps for every scene image with Depth Anything V2 Small (free, local, CPU). Output: build/depth/<name>.npy
(float32, 0 = far, 1 = near, same size as the image) + a preview png."""
import sys, glob, os, numpy as np, torch, cv2
from PIL import Image
from transformers import pipeline
torch.set_num_threads(4)
pipe = pipeline('depth-estimation', model='depth-anything/Depth-Anything-V2-Small-hf', device='cpu')
for f in sorted(glob.glob('assets/images/*.png')):
    name = os.path.splitext(os.path.basename(f))[0]; out = f'build/depth/{name}.npy'
    if os.path.exists(out): continue
    im = Image.open(f).convert('RGB')
    d = pipe(im)['predicted_depth'].squeeze().float().numpy()          # relative inverse depth (bigger = nearer)
    d = cv2.resize(d, im.size, interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(d, 1), np.percentile(d, 99); d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)
    g = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    d = cv2.ximgproc.guidedFilter(g, d, 8, 1e-3) if hasattr(cv2, 'ximgproc') else cv2.bilateralFilter(d, 9, .1, 7)
    np.save(out, d.astype(np.float32)); cv2.imwrite(f'build/depth/{name}.jpg', (np.clip(d, 0, 1) * 255).astype(np.uint8))
    print('depth', name, d.shape, flush=True)
