import sys,glob
from PIL import Image, ImageDraw
fs=sorted(glob.glob(sys.argv[1]+'/p*.jpg'));S=300;cols=7
rows=(len(fs)+cols-1)//cols
sheet=Image.new('RGB',(cols*S,rows*S),'black');d=ImageDraw.Draw(sheet)
for i,f in enumerate(fs):
    im=Image.open(f);im.thumbnail((S,S));x=(i%cols)*S;y=(i//cols)*S
    sheet.paste(im,(x+(S-im.width)//2,y+(S-im.height)//2));d.text((x+6,y+6),f.split('/')[-1][:3],fill='yellow')
sheet.save(sys.argv[2])
