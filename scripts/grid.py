import sys
from PIL import Image, ImageDraw
src,out=sys.argv[1],sys.argv[2]; step=int(sys.argv[3]) if len(sys.argv)>3 else 100
crop=tuple(map(int,sys.argv[4].split(','))) if len(sys.argv)>4 else None
im=Image.open(src).convert('RGB')
if crop: im=im.crop(crop); ox,oy=crop[0],crop[1]
else: ox=oy=0
d=ImageDraw.Draw(im)
for x in range((ox//step+1)*step - ox, im.width, step):
    d.line([(x,0),(x,im.height)],fill=(255,0,0) if (x+ox)%(step*5)==0 else (255,255,0),width=1); d.text((x+2,2),str(x+ox),fill=(255,0,0))
for y in range((oy//step+1)*step - oy, im.height, step):
    d.line([(0,y),(im.width,y)],fill=(255,0,0) if (y+oy)%(step*5)==0 else (255,255,0),width=1); d.text((2,y+2),str(y+oy),fill=(255,0,0))
im.thumbnail((1600,1600)); im.save(out)
