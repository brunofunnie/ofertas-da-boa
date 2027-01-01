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
mask=Image.new('L',(S,S));box(ImageDraw.Draw(mask),0,0,S-1,S-1,66,255)
def render(i,proof):
 key,name,sc=shots[i];s=scripts[i];a=json.load(open(f'{i}.json'));times=[];n=0
 for line in s:times.append(a[n][1]);n+=len(line.split())
 times[0]=0;end=a[-1][1]+a[-1][2]+1.1;times.append(end)
 imgs={}
 for _,_,k,*_ in sc:
  if type(k)==int or k.startswith(('w','13_')):
   if k not in imgs:imgs[k]=np.array(Image.open(f'{k}.webp' if type(k)==int else k+'.jpg').convert('RGB'))
   if i==16:imgs[k]=cv2.resize(imgs[k],(1600,1600),interpolation=cv2.INTER_AREA)
 base=Image.new('RGB',(1080,1920),red);d=ImageDraw.Draw(base)
 disc(d,1040,870,730,'#9c2820');disc(d,-60,1160,530,'#731818')
 base.paste(logo,(60,123),logo);label(d,849,158,'PUBLICIDADE',33,cream,330,'Bold')
 box(d,44,406,S,S,66,ink)
 def frame(t):
  idx=max(v for v,row in enumerate(sc) if times[row[0]]<=t);j,title,k,*args=sc[idx];u=t-times[j];dur=(times[sc[idx+1][0]] if idx+1<len(sc) else end)-times[j];p=u/dur;im=base.copy();d=ImageDraw.Draw(im)
  label(d,530,289+22*(1-ease(u*5)),title or name,91,cream,953)
  if k in imgs:
   src=imgs[k];h,w=src.shape[:2];x,y,z,*point=args
   scale=S/(z*w)*(1+.07*(p if idx%2==0 else 1-p));dx=S/2-x*w*scale;dy=S/2-y*h*scale
   if i==6 or i==16 or k in ('13_1','13_2'):dx=min(0,max(S-w*scale,dx));dy=min(0,max(S-h*scale,dy))
   photo=Image.fromarray(cv2.warpAffine(src,np.array([[scale,0,dx],[0,scale,dy]]),(S,S),borderValue=(255,255,255)))
   if point:
    q,r=point[0];xx=q*w*scale+dx;yy=r*h*scale+dy;dd=ImageDraw.Draw(photo)
    rad=90+13*math.sin(6*u)
    for off,c,b in [(4,'white',15),(0,red,9)]:dd.ellipse((xx-rad-off,yy-rad-off,xx+rad+off,yy+rad+off),outline=c,width=b)
  else:photo=art(k,u,j)
  im.paste(photo,(44,388),mask)
  if title:
   l=max(v for v in range(len(s)) if times[v]<=t);line=s[l].replace('Uáp','WAP')
   label(d,526,1491,line,69,cream,913)
   box(d,110,1600,832,9,4,'#b85c48');box(d,110,1600,832*t/end,9,4,gold)
  else:
   y=1422+38*(1-ease(u*5));box(d,108,y,836,152,76,gold);label(d,527,y+71,'Clique no link da bio',67,ink,766)
   label(d,526,1640,'Podemos receber comissão pela compra.',36,cream,900,'Bold')
  return im
 if proof:
  out=Image.new('RGB',(len(sc)*180,320))
  for a1,row in enumerate(sc):out.paste(frame(times[row[0]]+.61).resize((180,320)),(a1*180,0))
  out.save(key+'.jpg');return
 cmd=f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i {i}.mp3 -af loudnorm=I=-16:TP=-1.5:LRA=8,apad -shortest -c:v libx264 -threads 4 -preset veryfast -crf {20 if i==16 else 17} -pix_fmt yuv420p -c:a aac -ar 48000 -b:a 160k -movflags +faststart ../{key}.mp4'
 proc=subprocess.Popen(cmd.split(),stdin=subprocess.PIPE)
 for f in range(math.ceil(end*24)):proc.stdin.write(frame(f/24).tobytes())
 proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':
 for i in map(int,sys.argv[2:]):render(i,sys.argv[1]=='proof')
