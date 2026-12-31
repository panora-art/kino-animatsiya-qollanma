#!/usr/bin/env python3
"""Normalize a local generated GLB while preserving genuine mesh geometry and vertex colours."""
import argparse,json
from pathlib import Path
import numpy as np,trimesh
from scipy.sparse import coo_matrix,diags
def main():
 p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('--output',required=True)
 p.add_argument('--triposr-upright',action='store_true',help='Rotate official TripoSR raw XYZ (depth,lateral,up) to glTF XYZ (lateral,up,depth). Verify orientation for new models.')
 p.add_argument('--smooth',type=int,default=0,help='Volume-preserving Taubin iterations (0–20 recommended).')
 p.add_argument('--height',type=float,default=None,help='Optional physical height in metres; do not guess a real-world scale.')
 a=p.parse_args();m=trimesh.load(a.input,force='mesh');v=np.array(m.vertices,dtype=float);f=np.array(m.faces,dtype=np.int32)
 if a.triposr_upright:v=v[:,[1,2,0]]
 baseline=v.copy()
 if a.smooth:
  if not 0<a.smooth<=20:raise ValueError('Smooth must be between 0 and 20')
  e=m.edges_unique;N=len(v);adj=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(N,N)).tocsr()
  lap=diags(1/np.maximum(1,np.asarray(adj.sum(axis=1)).ravel()))@adj
  for _ in range(a.smooth):v+=.39*(lap@v-v);v-=.40*(lap@v-v)
 shift=float(np.linalg.norm(v-baseline,axis=1).max())
 if a.height:
  if a.height<=0:raise ValueError('Height must be positive')
  lo,hi=v.min(0),v.max(0);v=(v-(lo+hi)/2)*(a.height/(hi[1]-lo[1]))
 m.vertices=v;m.export(a.output)
 check=trimesh.load(a.output,force='mesh')
 report={'vertices':len(check.vertices),'faces':len(check.faces),'watertight':bool(check.is_watertight),'max_native_smoothing_displacement':shift,'bounds':check.bounds.tolist()}
 Path(a.output).with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
