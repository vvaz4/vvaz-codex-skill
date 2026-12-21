"""python archive.py OUTPUT WIDTHxHEIGHT input.png ... ; one immutable revision per invocation."""
import hashlib,json,sys,shutil
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
size=tuple(map(int,sys.argv[2].split('x')));rows=[];images=[]
for arg in sys.argv[3:]:
 p=Path(arg);im=Image.open(p).convert('RGB');im.load()
 colors=sorted(im.resize((128,128)).quantize(colors=6).convert('RGB').getcolors(16384),reverse=True)
 rows.append(dict(name=p.name,size=im.size,expected=size,size_ok=im.size==size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),dominant=[c for _,c in colors]))
 im.thumbnail((300,300));images.append(im)
if len({r['name'] for r in rows})!=len(rows):raise ValueError('duplicate basename')
i=1
while True:
 d=root/f'V{i:02}'
 try:d.mkdir();break
 except FileExistsError:i+=1
sheet=Image.new('RGB',(320*min(len(rows),4),350*((len(rows)+3)//4)),'#fdf8ed');draw=ImageDraw.Draw(sheet)
for i,(arg,im) in enumerate(zip(sys.argv[3:],images)):
 shutil.copyfile(arg,d/Path(arg).name);x=i%4*320;y=i//4*350;sheet.paste(im,(x+(320-im.width)//2,y));draw.text((x+8,y+307),rows[i]['name'],fill='#0F163D')
sheet.save(d/'contact.jpg',quality=93);(d/'manifest.json').write_text(json.dumps(rows,indent=2),'utf8');print(d)
