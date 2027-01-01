from montar import *
from pathlib import Path
# start, clip, in, speed, centre, relative height
seq={
0:[(0,'v0_12',5.7,1.45,.5,.44,.92),(1.35,'v0_12',9.3,1.1,.49,.49,.77),(2.74,'v0_12',11.1,1.5,.5,.48,.9),(4.22,'phone',0,1,.5,.5,1.38),(6.1,'v0_12',6.4,.86,.52,.49,.78),(7.6,'jars',0,1,.5,.5,1.77),(9.31,'v0_12',2.8,1.35,.5,.49,.91),(10.58,'v0_12',7.9,1.4,.48,.51,.95),(12.12,'v0_12',5.5,.69,.5,.47,1.05)],
1:[(0,'v1_7',22.4,1.2,.475,.44,.78),(1.2,'v1_7',26.2,1.25,.49,.49,.72),(2.7,'v1_1',15,1.4,.49,.5,.94),(3.65,'v1_7',0,1,.5,.46,.87),(5.65,'v1_7',5,1.4,.49,.43,.8),(7.12,'v1_7',7.1,.9,.53,.51,.91),(8.4,'1.webp',0,0,.53,.28,.7),(9.75,'v1_7',11.9,.78,.50,.5,.78),(11.12,'v1_7',22.15,.89,.48,.42,.73)],
6:[(0,'v2_6',14.23,.85,.41,.4,.71),(1.63,'v2_6',10.2,1,.5,.38,.74),(2.98,'v2_6',1.6,1.43,.48,.39,.71),(4.22,'v2_6',7.1,1,.52,.39,.72),(5.56,'v2_6',8.4,1.12,.5,.38,.72),(6.42,'6.webp',0,0,.61,.68,.52),(7.55,'v2_6',11.55,1.08,.51,.4,.71),(8.71,'v2_6',14,.83,.36,.43,.66),(10.68,'v2_6',14.02,.42,.42,.39,.74)],
13:[(0,'corn',1,1.3,.5,.5,1),(1.28,'13_2.jpg',0,0,.6,.27,.77),(2.49,'13.webp',0,0,.46,.46,1.24),(3.76,'13_5.jpg',0,0,.65,.45,.95),(4.97,'13.webp',0,0,.44,.2,.54),(5.67,'13_1.jpg',0,0,.47,.4,.85),(6.67,'grain',0,1,.5,.5,1),(7.94,'13_1.jpg',0,0,.44,.73,.54),(8.96,'13_2.jpg',0,0,.44,.55,1.04),(10.25,'corn',6,1.4,.49,.5,.96),(11.54,'13_1.jpg',0,0,.47,.5,1.14),(13.2,'13.webp',0,0,.46,.46,1.23)],
16:[(0,'236',2,1.55,.49,.48,.99),(.87,'w4.jpg',0,0,.72,.62,.65),(1.59,'w13.jpg',0,0,.76,.64,.51),(2.41,'w2.jpg',0,0,.28,.58,.82),(3.56,'w4.jpg',0,0,.7,.58,.55),(4.62,'w10.jpg',0,0,.68,.55,.5),(5.92,'w13.jpg',0,0,.73,.62,.63),(7,'w10.jpg',0,0,.27,.46,.72),(8.69,'w6.jpg',0,0,.47,.47,1),(9.83,'w6.jpg',0,0,.36,.65,.57),(11.15,'w2.jpg',0,0,.31,.55,1),(12.83,'w4.jpg',0,0,.53,.53,1.23)]}
hooks={0:'Qual é qual?',1:'Gema molinha?',6:'Direto no copo!',13:'Milho fresquinho?',16:'Café no sofá?'}
tags={0:'Mini impressora',1:'Timer de ovos',6:'Espremedor USB',13:'Debulhador',16:'WAP Spot Cleaner W3'}
def render(i,proof):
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
  j=max(j for j,r in enumerate(sc) if t>=r[0]);start,k,off,speed,x,y,z=sc[j];u=t-start;p=u/((sc[j+1][0] if j+1<len(sc) else end)-start)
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
  title=hooks[i] if t<2.45 else tags[i]
  sz=80 if t<2.45 else 52
  tw=min(910,font(sz,'Black').getlength(title)+69);yy=275+int(45*(1-ease((t if t<2.45 else t-2.45)*5)))
  box(d,61,yy-58,tw,115,26,gold if t<2.45 else red);label(d,61+tw/2,yy-5,title,sz,ink if t<2.45 else cream,tw-39)
  if i==0 and 6.1<=t<7.6:
   yp=1100-180*ease((t-6.1)*2.5);box(d,335,yp,390,134,13,"white");label(d,530,yp+61,"AÇÚCAR",72,ink)
  t=now
  if t<lines[-(3 if i in (1,13) else 2)][0]-.04:
   _,words,n=max((l for l in lines if l[0]<=t+.1),default=lines[0]);active=sum(a[n+q][1]<=t+.055 for q in range(len(words)))-1
   groups=[words]
   if font(74,'Black').getlength(' '.join(words))>858:
    cut=min(range(1,len(words)),key=lambda q:abs(len(' '.join(words[:q]))-len(' '.join(words[q:]))));groups=[words[:cut],words[cut:]]
   ct=0
   for z1,group in enumerate(groups):
    ft=font(74,'Black');left=514-ft.getlength(' '.join(group))/2
    for wd in group:
     yy=1475-100*(len(groups)-1-z1);d.text((left,yy),wd,font=ft,anchor='lm',fill=gold if ct==active else 'white',stroke_width=6,stroke_fill='#241919');left+=ft.getlength(wd+' ');ct+=1
  else:
   yy=1448+int(9*math.sin(6*t));box(d,84,yy-78,868,156,78,gold);label(d,518,yy-7,'Clique no link da bio',69,ink,792)
  return im
 src=None
 if proof:
  strip=Image.new('RGB',(135*len(sc),240))
  for n1,r in enumerate(sc):strip.paste(frame(r[0]+.43).resize((135,240)),(n1*135,0))
  strip.save(key+'.jpg');return
 mix=f'[1:a]pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,apad[v];[2:a]loudnorm=I=-31:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.13,afade=t=out:st={end-1.05}:d=1[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]'
 cmd=f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -c:v libx264 -threads 4 -preset veryfast -crf 18 -pix_fmt yuv420p {i}-visual.mp4'.split()
 if sys.argv[1]=='mix':
  subprocess.run(['ffmpeg','-v','error','-y','-i',f'{i}.mp3','-i','m.mp3','-filter_complex',mix.replace('[1:a]','[0:a]').replace('[2:a]','[1:a]'),'-map','[a]','-t',str(end),'-ar','48000','-ac','2','-b:a','192k',f'../audio/{key}.mp3'],check=True)
  subprocess.run(['ffmpeg','-v','error','-y','-i',f'{i}-visual.mp4','-i',f'{i}.mp3','-i','m.mp3','-filter_complex',mix,'-map','0:v','-map','[a]','-t',str(end),'-c:v','copy','-c:a','aac','-ar','48000','-ac','2','-b:a','192k','-movflags','+faststart',f'../{key}.mp4'],check=True)
  return
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for f in range(math.ceil(end*24)):proc.stdin.write(frame(f/24).tobytes())
 proc.stdin.close();assert proc.wait()==0
for i in map(int,sys.argv[2:]):render(i,sys.argv[1]=='proof')
