#!/usr/bin/env python3
"""Local orthographic visual-hull mesh reconstruction from calibrated silhouettes.
No image or model data is uploaded. A real triangulated mesh is returned by marching cubes.
This is an exterior-shape algorithm, not a neural facial-identity reconstructor.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes,binary_closing,binary_dilation,label,gaussian_filter
from skimage.measure import marching_cubes
import trimesh

def segment(image:Image.Image)->np.ndarray:
    if image.mode=="RGBA":
        a=np.asarray(image); alpha=a[:,:,3]
        if alpha.min()<32 and alpha.max()>200: return alpha>127
    a=np.asarray(image.convert("RGB"),dtype=np.float32)
    # For a neutral background: a chromatic or dark component is foreground.
    corner=np.concatenate([a[:10,:10].reshape(-1,3),a[:10,-10:].reshape(-1,3),a[-10:,:10].reshape(-1,3),a[-10:,-10:].reshape(-1,3)])
    bg=np.median(corner,axis=0);d=np.linalg.norm(a-bg,axis=2)
    raw=d>35
    raw=binary_closing(raw,iterations=2); lab,n=label(raw)
    if n==0:raise ValueError("Foreground mask is empty; provide a transparent PNG or explicit black/white mask")
    sizes=np.bincount(lab.ravel());sizes[0]=0
    mask=binary_fill_holes(lab==np.argmax(sizes))
    if mask.sum()<.01*mask.size or mask.sum()>.98*mask.size:raise ValueError("Foreground segmentation implausible; use a manually prepared alpha mask")
    return mask

def centered_mask(mask:np.ndarray,height:int,width:int,anchor:float|None=None)->np.ndarray:
    ys,xs=np.where(mask)
    y0,y1=ys.min(),ys.max()+1
    if anchor is None: anchor=mask.shape[1]/2
    scale=(height-4)/(y1-y0)
    # Keep the optical image centre rather than center each silhouette independently.
    src=Image.fromarray(mask.astype(np.uint8)*255)
    src=src.crop((0,y0,mask.shape[1],y1)).resize((max(1,round(mask.shape[1]*scale)),height-4),Image.Resampling.NEAREST)
    out=Image.new("L",(width,height),0)
    out.paste(src,(round(width/2-anchor*scale),2))
    return np.asarray(out)>127

def carve(masks:list[np.ndarray],angles:list[float],resolution:int=144,tolerance:int=1,votes:int|None=None):
    if len(masks)<2 or len(masks)!=len(angles):raise ValueError("At least two aligned masked views and one angle per image required")
    H,W=masks[0].shape
    if any(x.shape!=(H,W) for x in masks):raise ValueError("Masks must have the same calibrated dimensions")
    threshold=len(masks) if votes is None else votes
    if not 2<=threshold<=len(masks):raise ValueError("Invalid vote threshold")
    # Pixel-space orthographic projection. x = lateral, y = up, z = anterior.
    xs=np.linspace(-W*.56,W*.56,resolution,dtype=np.float32)
    zs=np.linspace(-W*.56,W*.56,resolution,dtype=np.float32)
    ys=np.linspace(0,H-1,round(resolution*H/W),dtype=np.float32)
    X,Z=np.meshgrid(xs,zs,indexing='ij');counts=np.zeros((len(ys),len(xs),len(zs)),np.uint8)
    iy=np.rint(ys).astype(int)
    for mask,ang in zip(masks,angles):
        a=math.radians(ang);u=np.rint(X*math.cos(a)+Z*math.sin(a)+W/2).astype(int);valid=(u>=0)&(u<W)
        if tolerance:mask=binary_dilation(mask,iterations=tolerance)
        mask=mask[:,np.clip(u,0,W-1)]
        counts+=mask[iy]&valid[None,:,:]
    occ=counts>=threshold
    if occ.sum()<100:raise ValueError("Intersection empty. Check camera calibration, scale, masks, or vote tolerance.")
    # Pad the volume so the open crop at bottom is closed by an actual mesh cap.
    vol=np.pad(occ.astype(np.float32),1)
    vol=gaussian_filter(vol,.68)
    v,f,_,_=marching_cubes(vol,.49,allow_degenerate=False)
    v-=1.
    vx=np.interp(v[:,1],np.arange(len(xs)),xs)
    vy=(H/2)-np.interp(v[:,0],np.arange(len(ys)),ys)
    vz=np.interp(v[:,2],np.arange(len(zs)),zs)
    vv=np.column_stack([vx,vy,vz])/(H-4)
    mesh=trimesh.Trimesh(vertices=vv,faces=f,process=True)
    parts=mesh.split(only_watertight=False);mesh=max(parts,key=lambda p:len(p.faces))
    trimesh.repair.fix_normals(mesh)
    return mesh,{"views":len(masks),"resolution":resolution,"votes_required":threshold,"vertices":len(mesh.vertices),"faces":len(mesh.faces),"watertight":bool(mesh.is_watertight),"method":"calibrated silhouette consensus and marching cubes"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--views",nargs="+",required=True);p.add_argument("--angles",nargs="+",type=float,required=True);p.add_argument("--output",required=True);p.add_argument("--resolution",type=int,default=144);p.add_argument("--height",type=int,default=384);p.add_argument("--width",type=int,default=384);p.add_argument("--votes",type=int);p.add_argument("--tolerance",type=int,default=1);a=p.parse_args()
    masks=[centered_mask(segment(Image.open(v)),a.height,a.width) for v in a.views]
    m,s=carve(masks,a.angles,a.resolution,a.tolerance,a.votes)
    m.export(a.output);Path(a.output).with_suffix(".json").write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))
if __name__=="__main__":main()
