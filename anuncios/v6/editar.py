import os,sys
from pathlib import Path
out=Path(__file__).resolve().parent
os.chdir(out.parent/'v3'/'fontes')
sys.path.insert(0,os.getcwd())
from montar import *
sig=out.parent/'assinatura'/'curadoria-maria-julia.wav'
textos=['A gente escolhe a dedo','e te mostra como funciona,','pra você comprar sem surpresa.']
# Pausas da voz original, início da chamada e ajuste de volume da assinatura
params={0:(11.92,12.027,-3),1:(10.32,10.453,-4.5),6:(10.70,10.8,-2.5),16:(10.24,10.36,-3)}
clips={
0:[('v0_12',4.9,.95,.51,.47,1),('v0_12',11.7,1.2,.51,.5,.91),('v0_12',6.15,.73,.5,.5,.8)],
1:[('v1_1',14.7,1.1,.47,.49,.89),('v1_7',7.15,.83,.53,.5,.85),('v1_7',26.25,.86,.49,.49,.72)],
6:[('v2_6',2.1,1.15,.5,.38,.73),('v2_6',10.8,1.32,.5,.38,.73),('v2_6',14.05,.81,.4,.39,.72)],
16:[('w2.jpg',0,0,.3,.54,.93),('w10.jpg',0,0,.69,.53,.63),('w6.jpg',0,0,.43,.52,.91)]}
N=118
dur=N/24
def insert(i):
 shade=Image.fromarray(np.tile(np.uint8(np.interp(np.arange(1920),[0,470,1030,1430,1920],[170,0,0,187,215]))[:,None],(1,1080)))
 dark=Image.new('RGB',shade.size,'#140e14')
 for j,(k,off,speed,x,y,z) in enumerate(clips[i]):
  start,stop=[(0,34),(34,72),(72,N)][j]
  if speed:
   cap=cv2.VideoCapture(k+'.mp4');fps=cap.get(5);cap.set(1,int(off*fps))
  else:src=cv2.imread(k)
  for n in range(start,stop):
   u=(n-start)/24;p=(n-start)/(stop-start)
   if speed:
    while cap.get(1)<=int((off+u*speed)*fps):
     ok,src=cap.read();assert ok
     if k=='v0_12':src=cv2.rotate(src,cv2.ROTATE_90_CLOCKWISE)
   h,w=src.shape[:2];s=1920/(h*z)*(1+(.11 if speed else .25)*(p if j!=1 else 1-p)+.1*(1-ease(u*6)))
   dx=min(0,max(1080-w*s,540-w*x*s));dy=min(0,max(1920-h*s*(.785 if i==6 else 1),960-h*y*s))
   pic=cv2.warpAffine(src,np.array([[s,0,dx],[0,s,dy]]),(1080,1920))
   if u<.1:pic=cv2.blur(pic,(int(48*(1-ease(u*10)))+1,1))
   im=Image.composite(dark,Image.fromarray(cv2.cvtColor(pic,cv2.COLOR_BGR2RGB)),shade)
   d=ImageDraw.Draw(im);im.paste(logo,(62,126),logo)
   lines=[['A gente escolhe','a dedo'],['e te mostra','como funciona,'],['pra você comprar','sem surpresa.']][j]
   for q,line in enumerate(lines):
    ft=font(78,'Black')
    d.text((517,1370+q*105+round(25*(1-ease(u*6)))),line,font=ft,fill='white' if not q else gold,stroke_width=6,stroke_fill='#241919',anchor='mm')
   yield im
  if speed:cap.release()

seq={
0:[(0,'v0_12',5.7,1.45,.5,.44,.92),(1.35,'v0_12',9.3,1.1,.49,.49,.77),(2.74,'v0_12',11.1,1.5,.5,.48,.9),(4.22,'phone',0,1,.5,.5,1.38),(6.1,'v0_12',6.4,.86,.52,.49,.78),(7.6,'jars',0,1,.5,.5,1.77),(9.31,'v0_12',2.8,1.35,.5,.49,.91),(10.58,'v0_12',7.9,1.4,.48,.51,.95),(12.12,'v0_12',5.5,.69,.5,.47,1.05)],
1:[(0,'v1_7',22.4,1.2,.475,.44,.78),(1.2,'v1_7',26.2,1.25,.49,.49,.72),(2.7,'v1_1',15,1.4,.49,.5,.94),(3.65,'v1_7',0,1,.5,.46,.87),(5.65,'v1_7',5,1.4,.49,.43,.8),(7.12,'v1_7',7.1,.9,.53,.51,.91),(8.4,'1.webp',0,0,.53,.28,.7),(9.75,'v1_7',11.9,.78,.50,.5,.78),(11.12,'v1_7',22.15,.89,.48,.42,.73)],
6:[(0,'v2_6',14.23,.85,.41,.4,.71),(1.63,'v2_6',10.2,1,.5,.38,.74),(2.98,'v2_6',1.6,1.43,.48,.39,.71),(4.22,'v2_6',7.1,1,.52,.39,.72),(5.56,'v2_6',8.4,1.12,.5,.38,.72),(6.42,'6.webp',0,0,.61,.68,.52),(7.55,'v2_6',11.55,1.08,.51,.4,.71),(8.71,'v2_6',14,.83,.36,.43,.66),(10.68,'v2_6',14.02,.42,.42,.39,.74)],
13:[(0,'corn',1,1.3,.5,.5,1),(1.28,'13_2.jpg',0,0,.6,.27,.77),(2.49,'13.webp',0,0,.46,.46,1.24),(3.76,'13_5.jpg',0,0,.65,.45,.95),(4.97,'13.webp',0,0,.44,.2,.54),(5.67,'13_1.jpg',0,0,.47,.4,.85),(6.67,'grain',0,1,.5,.5,1),(7.94,'13_1.jpg',0,0,.44,.73,.54),(8.96,'13_2.jpg',0,0,.44,.55,1.04),(10.25,'corn',6,1.4,.49,.5,.96),(11.54,'13_1.jpg',0,0,.47,.5,1.14),(13.2,'13.webp',0,0,.46,.46,1.23)],
16:[(0,'236',2,1.55,.49,.48,.99),(.87,'w4.jpg',0,0,.72,.62,.65),(1.59,'w13.jpg',0,0,.76,.64,.51),(2.41,'w2.jpg',0,0,.28,.58,.82),(3.56,'w4.jpg',0,0,.7,.58,.55),(4.62,'w10.jpg',0,0,.68,.55,.5),(5.92,'w13.jpg',0,0,.73,.62,.63),(7,'w10.jpg',0,0,.27,.46,.72),(8.69,'w6.jpg',0,0,.47,.47,1),(9.83,'w6.jpg',0,0,.36,.65,.57),(11.15,'w2.jpg',0,0,.31,.55,1),(12.83,'w4.jpg',0,0,.53,.53,1.23)]}
def closing(i,split):
 sc=seq[i];a=json.load(open(f'{i}.json'));end=a[-1][1]+a[-1][2]+1.1;key=shots[i][0];lines=[];n=0
 for line in scripts[i]:
  words=line.replace('Uáp','WAP').split();lines.append((a[n][1],words,n));n+=len(words)
 fade=np.interp(np.arange(1920),[0,220,520,1090,1450,1920],[.64,.26,0,0,.62,.89])
 shade=Image.fromarray(np.tile(np.uint8(fade[:,None]*255),(1,1080)));black=Image.new('RGB',(1080,1920),'#140e14')
 cap=None;prev=-1
 old=json.load(open(f'{i}-base.json'))
 assert len(old)==len(a)==n
 oldend=sum(old[-1][1:])+1.1
 def frame(now):
  t=float(np.interp(now,[0]+[r[0] for r in lines]+[end],[0]+[old[r[2]][1] for r in lines]+[oldend]))
  nonlocal cap,prev,src
  j=max(j for j,r in enumerate(sc) if t>=r[0]);start,k,off,speed,x,y,z=sc[j];u=t-start;p=u/((sc[j+1][0] if j+1<len(sc) else oldend)-start)
  if prev!=j:
   if cap:cap.release()
   cap=None;prev=j
   if not speed:src=np.array(Image.open(k).convert('RGB'))
   elif k not in ['phone','jars','grain']:
    cap=cv2.VideoCapture(k+'.mp4');cap.set(1,int((off+u*speed)*cap.get(5)))
  if cap:
   f=int((off+u*speed)*cap.get(5))
   while int(cap.get(1))<=f:
    ok,b=cap.read()
    if not ok:break
    src=cv2.cvtColor(b,cv2.COLOR_BGR2RGB)
    if k=='v0_12':src=cv2.rotate(src,cv2.ROTATE_90_CLOCKWISE)
  if k in ['phone','jars']:src=np.array(art(k,u,6))
  if k=='grain':
   im=Image.new('RGB',(1080,1920),'#ffcf44');d=ImageDraw.Draw(im)
   for h in range(64):
    xx=540+int(460*math.sin(h*43));yy=1600*((u*1.15+h*.053)%1)**2
    box(d,xx,yy,55,65,22,'#df7815');box(d,xx,yy,51,55,22,'#fff0a2')
   box(d,132,866,816,407,115,'#fff7de');box(d,96,838,888,58,25,red);label(d,540,1050,'Tudo no pote',90,red);src=np.array(im)
  h,w=src.shape[:2];zoom=(.07 if speed else .24);scale=1920/(h*z)*(1+zoom*(p if j%2==0 else 1-p)+.12*(1-ease(u*6)))
  dx=540-w*x*scale;dy=960-h*y*scale
  if k in ['v2_6','v1_7']:dy=min(0,max(1920-h*scale*.785,dy)) if k=='v2_6' or 3.8<t<7.1 else min(0,max(1920-h*scale,dy))
  if w*scale>=1080:dx=max(1080-w*scale,min(0,dx))
  theta=(0 if speed else (p-.5)*6*(-1)**j);M=cv2.getRotationMatrix2D((w*x,h*y),theta,scale);M[:,2]+=[dx+w*x*(scale-1),dy+h*y*(scale-1)]
  out=cv2.warpAffine(src,M,(1080,1920),borderMode=cv2.BORDER_REPLICATE)
  if u<.115 and j:
   q=1-ease(u/.115);out=cv2.blur(out,(1+int(65*q),1));out=cv2.convertScaleAbs(out,alpha=1,beta=62*q)
  im=Image.composite(black,Image.fromarray(out),shade);d=ImageDraw.Draw(im)
  im.paste(logo,(62,126),logo)
  box(d,219,1392,598,110,55,gold)
  label(d,518,1442,'Clique no link da bio',47,ink,540)
  return im
 src=None
 for idx in range(split,math.ceil(end*24)):
  yield frame(idx/24)

codes={0:'00139',1:'00141',6:'00136',16:'00125'}
def header(im,i):
 d=ImageDraw.Draw(im)
 box(d,505,73,475,176,32,red)
 label(d,742,99,'Pra achar rápido no site,',32,cream,436,'Bold')
 label(d,742,139,'digite este código',33,cream,430)
 box(d,530,166,425,70,35,gold)
 d.ellipse((609,182,637,210),outline=ink,width=5)
 d.line((633,206,648,221),fill=ink,width=6)
 for n,digit in enumerate(codes[i]):
  label(d,688+n*43,198,digit,54,ink)
 return im

def build(i):
 key=shots[i][0]
 split=math.ceil((params[i][1]-.04)*24)
 src=out.parent/'v4'/(key+'.mp4')
 filt=f'[0:v]trim=end_frame={split},setpts=PTS-STARTPTS,setsar=1[base];[1:v]format=yuv420p,setsar=1[tail];[base][tail]concat=n=2:v=1:a=0[v]'
 cmd=['ffmpeg','-v','error','-y','-i',str(src)]+ '-f rawvideo -s 1080x1920 -pix_fmt rgb24 -r 24 -i - -filter_complex'.split()+[filt,'-map','[v]','-map','0:a']+'-c:a copy -c:v libx264 -threads 4 -preset veryfast -crf 17 -movflags +faststart'.split()+[str(out/src.name)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for group in (insert(i),closing(i,split)):
  for im in group: proc.stdin.write(header(im,i).tobytes())
 proc.stdin.close()
 assert proc.wait()==0
if __name__=='__main__':
 for i in map(int,sys.argv[1:]):build(i)
