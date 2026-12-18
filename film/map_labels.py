from factory import file, out
from PIL import Image, ImageDraw, ImageFont

im=Image.open(file(2,2)).convert('RGBA')
over=Image.new('RGBA',im.size)
d=ImageDraw.Draw(over)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Baskerville.ttc',33)
caption=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',16)
names=['Claus','Polaris','Prism','Frost','Aurora','Krampus']
roles=['PRODUCTION CONTROL','MARKET RESEARCH','VIDEO ANALYSIS','3D ENGINEERING','FILM PRODUCTION','QUALITY CONTROL']
for i,(name,role) in enumerate(zip(names,roles)):
    x=im.width*(1+2*(i if i<3 else 5-i))//6
    y=82 if i<3 else im.height-82
    direction=1 if i<3 else -1
    end=y+direction*123
    d.line((x,y,x,end),fill='#ffce7d',width=2)
    d.ellipse((x-5,end-5,x+5,end+5),fill='#ffce7d',outline='#392315')
    d.rounded_rectangle((x-130,y-42,x+130,y+42),radius=8,fill=(8,27,33,231),outline='#ffce7d',width=2)
    d.text((x,y-14),f'0{i+1}   {name}',font=font,anchor='mm',fill='#fff2cf')
    d.text((x,y+20),role,font=caption,anchor='mm',fill='#ffc87e')
Image.alpha_composite(im,over).convert('RGB').save(out/'overview.jpg',quality=96)
