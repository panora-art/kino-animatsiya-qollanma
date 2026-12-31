#!/usr/bin/env python3
"""Generate a non-personal technical bust silhouette test and reconstruct its visual hull."""
from pathlib import Path
import json,math
import numpy as np
from PIL import Image,ImageDraw
from multiview_hull import carve
# A synthetic analytic shape, not a photograph or any user's likeness.
N=140;H=W=320
x,y,z=np.meshgrid(np.linspace(-1,1,N),np.linspace(-1,1,N),np.linspace(-1,1,N),indexing='ij')
head=(x/.40)**2+((y-.38)/.50)**2+((z-.04)/.44)**2<=1
nose=(x/.10)**2+((y-.27)/.12)**2+((z-.45)/.16)**2<=1
neck=(x/.19)**2+((z+.015)/.21)**2<=1;neck&=(y>=-.28)&(y<=.09)
torso=(x/.76)**2+((y+.50)/.34)**2+(z/.37)**2<=1
ear=((np.abs(x)-.40)/.065)**2+((y-.30)/.13)**2+(z/.09)**2<=1
occ=head|nose|neck|torso|ear
verts=np.column_stack([x[occ],y[occ],z[occ]]);angles=[0,45,90,135,180,225,270,315]
masks=[];out=Path(__file__).parent/'demo';out.mkdir(exist_ok=True)
for ang in angles:
 a=math.radians(ang);u=np.rint((verts[:,0]*math.cos(a)+verts[:,2]*math.sin(a))*(W-1)/2+W/2).astype(int);v=np.rint((1-verts[:,1])*(H-1)/2).astype(int)
 mask=np.zeros((H,W),bool);mask[np.clip(v,0,H-1),np.clip(u,0,W-1)]=True
 from scipy.ndimage import binary_closing,binary_fill_holes,binary_dilation
 mask=binary_fill_holes(binary_closing(binary_dilation(mask,iterations=1),iterations=1))
 masks.append(mask);Image.fromarray(mask.astype(np.uint8)*255).save(out/f'{ang:03}.png')
m,s=carve(masks,angles,resolution=104,tolerance=1,votes=8)
m.export(out/'synthetic-bust.glb')
s['input']='procedural analytic bust; no personal input';s['method']='8-view silhouette intersection, marching cubes'
(out/'result.json').write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))
# Small self-contained SVG contact sheet: raster masks converted into row runs.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="860" height="455" viewBox="0 0 860 455"><rect width="860" height="455" fill="#171d24"/><text x="22" y="28" fill="#e5e9ee" font-family="sans-serif" font-size="16">Eight calibrated silhouettes · synthetic geometry test</text>']
for i,mask in enumerate(masks):
 col=i%4;row=i//4;ox=14+col*210;oy=39+row*205
 svg.append(f'<rect x="{ox}" y="{oy}" width="198" height="194" rx="5" fill="#293039"/>')
 p=[]
 for y in range(0,H,3):
  xs=np.where(mask[y])[0]
  if len(xs):p.append(f'M{ox+14+xs[0]*.53:.1f},{oy+8+y*.53:.1f}h{(xs[-1]-xs[0]+1)*.53:.1f}v1.65h-{(xs[-1]-xs[0]+1)*.53:.1f}z')
 svg.append('<path fill="#97cdbb" d="'+' '.join(p)+'"/>')
 svg.append(f'<text x="{ox+9}" y="{oy+185}" fill="#e5e9ee" font-family="sans-serif" font-size="11">{angles[i]}°</text>')
svg.append('</svg>');(out/'synthetic-turnaround.svg').write_text(''.join(svg))
