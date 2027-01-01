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
import json,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sig='../../assinatura/marca-e-curadoria.wav'
extra=3.875
intro=json.load(open('../../assinatura/marca.json'))
# Início no anúncio, início e fim no original, centro horizontal e vertical e aproximação
plans={
0:[(0,37.05,38.33,.274,.54,1.04),(1.48,1.1,3.5,.49,.48,1.14),(3.22,23.93,26.76,.683,.50,1.01),(5.54,28.46,30.54,.29,.59,1.04),(7.18,30.57,31.8,.29,.58,1.16),(8.46,9.55,11.55,.5,.51,1),(9.8,12.05,14.69,.51,.5,1),(11.36,31.91,34.38,.683,.5,1),(13.04,34.45,36.12,.29,.58,1.02),(14.73,38.57,40.39,.38,.52,1)],
16:[(0,14.46,17.65,.49,.52,1.06),(2.59,19.98,21.79,.5,.5,1),(4.49,1.25,3.92,.5,.53,1.17),(6.15,8.5,11.5,.5,.56,1.15),(9.36,4.14,6.1,.5,.5,1),(10.91,6.17,8.37,.5,.54,1),(12.68,11.57,13.08,.5,.56,1.13),(14.26,17.72,19.81,.5,.5,1),(16.48,22.05,23.64,.47,.64,1.37)]}
names={0:'01-impressora',16:'05-extratora'}
cuts={0:9.8,16:9.36}
groups={0:[0,4,8,10,14,16,20,25],16:[0,5,9,15,19,22,26,29]}
brand=['A gente escolhe a dedo','e te mostra como funciona,','pra você comprar sem surpresa.']
shadow=Image.fromarray(np.tile(np.uint8(np.interp(np.arange(1920),[0,460,1080,1500,1920],[163,0,0,160,207]))[:,None],(1,1080)))
dark=Image.new('RGB',shadow.size,'#10090b')
def caption(d,words,active,dy):
 ft=font(72,'Black')
 def size(a):return ft.getlength(' '.join(a))
 rows=[words]
 if size(words)>831:
  ix=min(range(1,len(words)),key=lambda n:abs(size(words[:n])-size(words[n:])))
  rows=[words[:ix],words[ix:]]
 n=0
 for r,row in enumerate(rows):
  x=518-size(row)/2
  for word in row:
   d.text((x,1470-99*(len(rows)-1-r)+dy),word,font=ft,anchor='lm',fill=gold if active==n or (active<0 and r==len(rows)-1) else 'white',stroke_width=6,stroke_fill='#261818')
   x+=size([word+' ']);n+=1
def run(i,proof):
 a=json.load(open(f'{i}.json'));cut=cuts[i];end=(18.5 if not i else 18.25)+extra
 sc=[]
 for start,*shot in plans[i]:
  # Distribui a fala adicional pelas tomadas de curadoria, sem repetir cenas.
  start+=extra*min(1,max(0,(start-cut)/4.9))
  sc.append((start,*shot))
 src='wap.mp4' if i else 'p14.mp4';cap=cv2.VideoCapture(src);fps=cap.get(5)
 assert all(v[2]<=w[1] for v,w in zip(sorted(sc,key=lambda x:x[1]),sorted(sc,key=lambda x:x[1])[1:]))
 ct=next(n for n,w in enumerate(a) if w['text']=='Pra')
 print(i,ct,[[t['text'] for t in a[l:r]] for l,r in zip(groups[i],groups[i][1:]+[ct])],flush=True)
 prev=-1;pic=None
 def frame(t):
  nonlocal prev,pic
  j=max(n for n,row in enumerate(sc) if row[0]<=t)
  start,b,e,x,y,zoom=sc[j];p=(t-start)/((sc[j+1][0] if j+1<len(sc) else end)-start)
  pos=int((b+(e-b)*p)*fps)
  if j!=prev:cap.set(1,pos);prev=j
  while int(cap.get(1))<=pos:
   ok,pic=cap.read();assert ok
  h,w=pic.shape[:2];s=1920/h*zoom*(1+.055*(p if j%2 else 1-p))
  dx=np.clip(540-w*x*s,1080-s*w,0);dy=np.clip(960-h*y*s,1920-s*h,0)
  raw=cv2.warpAffine(pic,np.array([[s,0,dx],[0,s,dy]]),(1080,1920))
  im=Image.composite(dark,Image.fromarray(cv2.cvtColor(raw,cv2.COLOR_BGR2RGB)),shadow)
  im.paste(logo,(62,126),logo);d=ImageDraw.Draw(im)
  if t<cut:
   s=('Olha essa água!' if i else 'Saiu a foto!') if t<2.45 else ('WAP Spot Cleaner W3' if i else 'Mini impressora')
   c=gold if t<2.45 else red
   ft=font(60,'Black');tw=round(ft.getlength(s))+65
   box(d,62,232,tw,105,28,c);label(d,62+tw/2,279,s,60,ink if c==gold else cream)
   n=max(l for l in groups[i] if l==0 or a[l]['start']<=t+.055)
   r=next((l for l in groups[i] if l>n),ct)
   words=[w['text'].replace('Uáp','WAP') for w in a[n:r]]
   active=max(0,sum(w['start']<=t+.055 for w in a[n:r])-1)
   caption(d,words,active,round(16*max(0,1-(t+.055-a[n]['start'])*7)))
  else:
   header(im,i);u=t-cut
   if u<extra:
    words=intro[:5] if u<1.44 else intro[5:]
    caption(d,[w['text'] for w in words],max(0,sum(w['start']<=u+.045 for w in words)-1),0)
   elif u<extra+4.9:
    u-=extra
    caption(d,brand[0 if u<1.4 else 1 if u<3 else 2].split(),-1,0)
   else:
    box(d,219,1392,598,110,55,gold);label(d,518,1442,'Clique no link da bio',47,ink,540)
  return im
 if proof:
  out=Image.new('RGB',(150*len(sc),266))
  for k,row in enumerate(sc):out.paste(frame(row[0]+.53).resize((150,266)),(150*k,0))
  out.save(f'{i}-proof.jpg');return
 fx=1 if i else 0
 delay=6250 if i else 5510
 mix=f"""[1:a]aresample=48000,asplit[x][y];[x]atrim=end={cut},afade=t=out:st={cut-.014}:d=0.014,asetpts=PTS-STARTPTS[l];[y]atrim=start={cut},asetpts=PTS-STARTPTS,afade=t=in:d=0.015[r];
 [2:a]volume=-2.4dB,asetpts=PTS-STARTPTS[s];[l][s][r]concat=n=3:v=0:a=1,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,asetpts=N/SR/TB,apad,atrim=duration={end}[voice];
 [3:a]atempo=0.877,loudnorm=I=-31:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.12,afade=t=out:st={end-1.4}:d=1.36[m];
 [4:a]loudnorm=I=-30:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.08,afade=t=out:st={2.8 if i else 1.5}:d=0.28,adelay={delay}:all=1[fx];
 [voice][m][fx]amix=inputs=3:duration=first:normalize=0,asplit[av][mp]"""
 cmd=f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i {i}.mp3 -i {sig} -i m.mp3 -i fx{fx}.wav -filter_complex'.split()+[mix]+f'-map 0:v -map [av] -c:v libx264 -threads 4 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -ar 48000 -ac 2 -b:a 192k -movflags +faststart ../{names[i]}.mp4 -map [mp] -b:a 192k ../audio/{names[i]}.mp3'.split()
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for n in range(round(end*24)):proc.stdin.write(frame(n/24).tobytes())
 proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':run(int(sys.argv[1]),'proof' in sys.argv)
