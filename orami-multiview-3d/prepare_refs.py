#!/usr/bin/env python3
"""Split a planned multi-view contact sheet into identically sized, local reference frames."""
from pathlib import Path
import argparse,json
from PIL import Image,ImageOps

def main():
    p=argparse.ArgumentParser();p.add_argument('sheet');p.add_argument('--cols',type=int,required=True);p.add_argument('--rows',type=int,required=True);p.add_argument('--margin',type=int,default=0);p.add_argument('--gutter',type=int,default=0);p.add_argument('--out',required=True);p.add_argument('--angles',nargs='+',type=float);a=p.parse_args()
    if a.cols<1 or a.rows<1 or a.margin<0 or a.gutter<0:raise ValueError("Positive grid dimensions and nonnegative margins required")
    im=ImageOps.exif_transpose(Image.open(a.sheet));W,H=im.size;cw=(W-2*a.margin-(a.cols-1)*a.gutter)//a.cols;ch=(H-2*a.margin-(a.rows-1)*a.gutter)//a.rows
    if cw<1 or ch<1:raise ValueError("Grid is larger than image")
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True);views=[]
    for idx in range(a.cols*a.rows):
        r,c=divmod(idx,a.cols);x=a.margin+c*(cw+a.gutter);y=a.margin+r*(ch+a.gutter);f=out/f'view-{idx:02}.png';im.crop((x,y,x+cw,y+ch)).save(f);views.append({"file":f.name,"angle":a.angles[idx] if a.angles and idx<len(a.angles) else None,"size":[cw,ch]})
    (out/'views.json').write_text(json.dumps(views,indent=2));print(f"Prepared {len(views)} views in {out}. Check optical centre, crop and scale before reconstruction.")
if __name__=='__main__':main()
