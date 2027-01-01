from voz import *
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np,io,cairosvg,math,subprocess,sys,functools
cv2.setNumThreads(2)
cream='#fff9ed'; gold='#ffcb49';red='#86201c';ink='#3a1416'
logo=Image.open(io.BytesIO(cairosvg.svg2png(url='logo-inversa.svg',output_width=360,output_height=69)))
@functools.lru_cache(None)
def font(n,b):return ImageFont.truetype('/usr/share/fonts/google-noto/NotoSans-'+b+'.ttf',n)
def label(d,x,y,s,n,c=ink,w=915,b='Black'):
 while font(n,b).getlength(s)>w:n-=1
 d.text((x,y),s,font=font(n,b),anchor='mm',fill=c)
def box(d,x,y,w,h,r,c):d.rounded_rectangle((x,y,x+w,y+h),r,fill=c)
def disc(d,x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def ease(t):return 1-(1-min(1,max(0,t)))**3
# caption index, headline, source, centre, crop width, optional focus point
shots={
0:('01-impressora','Mini impressora térmica',[(0,'Qual é qual?','jars'),(2,'Mini impressora',0,.50,.37,.94),(3,'Do celular pro pote','phone'),(5,'Papel adesivo',0,.29,.48,.56),(6,'Cada coisa no lugar','jars'),(7,'Sem cartucho',0,.5,.49,1.08),(9,'',0,.5,.5,1.13)]),
1:('02-temporizador','Temporizador de ovos',[(0,'Qual é o seu ponto?','eggs'),(2,'Temporizador de ovos',1,.52,.32,.62),(3,'Vai junto na panela','pot'),(5,'De olho na cor','pot'),(7,'Leia as marquinhas',1,.51,.34,.52),(9,'',1,.5,.5,1.12)]),
6:('03-espremedor','Espremedor portátil',[(0,'Direto no copo',6,.32,.62,.63),(2,'Espremedor portátil',6,.5,.5,1),(3,'Meia laranja',6,.53,.29,.58,(.53,.34)),(5,'Feche a tampa',6,.52,.25,.51),(6,'Aperte o botão',6,.57,.68,.53,(.62,.73)),(7,'Da fruta pro copo',6,.44,.46,.87),(8,'Olha o bico',6,.31,.56,.5,(.286,.455)),(10,'',6,.5,.5,1)]),
13:('04-debulhador','Debulhador de milho',[(0,'Milho fresquinho?',13,.65,.68,.69),(2,'Debulhador de milho',13,.5,.5,1.07),(3,'Encaixe a espiga','13_5',.66,.49,.79),(5,'Pressione','13_1',.5,.5,1),(6,'Grãos no potinho','13_1',.48,.71,.61),(8,'Recipiente removível','13_2',.5,.5,1),(10,'',13,.5,.5,1.13)]),
16:('05-extratora','WAP Spot Cleaner W3',[(0,'Café no sofá?','w4',.62,.62,.76),(1,'WAP Spot Cleaner W3','w13',.71,.63,.57),(3,'Borrife','w4',.7,.62,.52),(4,'Esfregue','w10',.69,.56,.61),(5,'Extraia','w13',.7,.64,.68),(6,'Água suja separada','w10',.29,.49,.65),(7,'E no carro?','w6',.5,.5,1),(9,'','w2',.37,.53,.91)])}
S=992
def art(k,t,j):
 im=Image.new('RGB',(S,S),'#fff2d6');d=ImageDraw.Draw(im)
 if k=='jars':
  for l,name in enumerate(['SAL','AÇÚCAR','FARINHA']):
   x=186+l*310;y=500+int(55*math.sin(t*2+l*2))
   box(d,x-137,y-208,274,457,57,'#c5ddda');box(d,x-120,y-112,240,345,40,'white');box(d,x-136,y-242,272,82,24,ink)
   if j==0:label(d,x,y+30,'?',134,red)
   else:
    p=ease((t-l*.19)*2.4)
    if p>.05:
     a=y+30-350*(1-p);box(d,x-112,a-53,224,106,12,gold);label(d,x,a,name,45,ink,206)
 elif k=='phone':
  box(d,255,93,482,806,70,ink);box(d,275,113,442,766,50,'white');box(d,400,128,192,36,18,ink)
  label(d,496,302,'Nova etiqueta',44);box(d,303,392,386,146,20,'#f8ecd4');label(d,496,463,'AÇÚCAR'[:int(t*5)+1]+'|',65)
  box(d,335,685,322,105,52,red);label(d,496,734,'Imprimir',48,cream)
 else:
  if k=='pot':
   box(d,16,442,960,112,40,ink)
   for r,c in [(412,ink),(390,'#9bb8bf'),(366,'#65bcca')]:disc(d,496,496,r,c)
   for h in range(24):
    a=h*2.4;r=320-60*math.sin(h+t*3);x=496+r*math.cos(a);y=496+r*math.sin(a);d.ellipse((x-10,y-10,x+10,y+10),outline='white',width=3)
   for x,y in [(344,354),(654,352),(347,648)]:d.ellipse((x-105,y-133,x+105,y+133),fill=cream)
   x=636;y=635-420*(1-ease(t*1.65)) if j==3 else 635
   d.ellipse((x-101,y-130,x+101,y+130),fill='#ff653e')
   if j==5:d.ellipse((x-101,y-130,x+101,y+130),outline='#ffd86d',width=int(1+75*min(t/2.5,1)))
   for l in range(3):d.arc((x-60+l*14,y-80+l*14,x+60-l*14,y+80-l*14),-35,60,fill=ink,width=5)
   label(d,496,945,'Ilustração',34)
  else:
   for h,name in enumerate(['Mole','Médio','Duro']):
    x=180+316*h;y=443-42*math.sin(t*3-h)
    for a,c in [(0,'#edd6ad'),(8,'white')]:d.ellipse((x-138+a,y-190+a,x+138-a,y+190-a),fill=c)
    disc(d,x,y+24,91,['#f2770b','#ffaa0c','#ffcc46'][h]);disc(d,x-26,y,16,'#ffe694');label(d,x,755,name,66)
 return im
