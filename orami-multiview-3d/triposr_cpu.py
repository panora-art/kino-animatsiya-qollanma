"""Local, CPU-only reconstruction adapter for the MIT-licensed official TripoSR.
No user image is sent over the network. Model weights/config are official Hugging Face.
"""
import sys,types,os,time,argparse
from pathlib import Path
import numpy as np, torch
from PIL import Image
from skimage.measure import marching_cubes as sk_marching_cubes
# The official torchmcubes fallback is not built for every Python/CPU combination.
# scikit-image returns the axes in array order; the official helper reverses those axes.
mc=types.ModuleType('torchmcubes')
def marching_cubes(vol,level):
 v,f,_,_=sk_marching_cubes(vol.detach().cpu().numpy(),level=level,allow_degenerate=False)
 return torch.from_numpy(np.ascontiguousarray(v[:,::-1])).float(),torch.from_numpy(np.ascontiguousarray(f)).long()
mc.marching_cubes=marching_cubes;sys.modules['torchmcubes']=mc
# We use already prepared, neutral-background input; no external background remover.
bg=types.ModuleType('rembg')
def disabled(*a,**kw):raise RuntimeError('Prepare an alpha-masked local input instead of calling rembg.')
bg.remove=disabled;sys.modules['rembg']=bg
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument('image');parser.add_argument('--repo-dir',required=True);parser.add_argument('--weights-dir',required=True);parser.add_argument('--resolution',type=int,default=128);parser.add_argument('--output',required=True);parser.add_argument('--color',action='store_true');parser.add_argument('--threads',type=int,default=6)
a=parser.parse_args();repo=Path(a.repo_dir).resolve();weights=Path(a.weights_dir).resolve();assert (repo/'tsr/system.py').is_file();assert (weights/'config.yaml').is_file() and (weights/'model.ckpt').is_file();sys.path.insert(0,str(repo));from tsr.system import TSR
torch.set_num_threads(a.threads);torch.set_num_interop_threads(1)
# Restrict the pretrained checkpoint load to tensors, even on older torch.
orig=torch.load
def safe_load(*args,**kw):kw['weights_only']=True;return orig(*args,**kw)
torch.load=safe_load
print('MODEL INIT',flush=True);t=time.time();model=TSR.from_pretrained(str(weights),config_name='config.yaml',weight_name='model.ckpt').to('cpu').eval()
model.renderer.set_chunk_size(16384);print('INIT_SECONDS',time.time()-t,flush=True)
im=Image.open(a.image).convert('RGB');t=time.time()
print('INFER',flush=True)
with torch.inference_mode():
 code=model([im],device='cpu')
print('INFER_SECONDS',time.time()-t, 'code shape',code.shape,flush=True);print('MESH EXTRACTION',a.resolution,flush=True);t=time.time()
with torch.inference_mode():mesh=model.extract_mesh(code,a.color,resolution=a.resolution)[0]
print('MESH_SECONDS',time.time()-t,'verts',len(mesh.vertices),'faces',len(mesh.faces),flush=True)
mesh.export(a.output);print('EXPORTED',a.output,'watertight',mesh.is_watertight,flush=True)
