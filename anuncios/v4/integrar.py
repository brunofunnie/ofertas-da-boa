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
   yy=270+int(30*(1-ease(n/6)))
   box(d,62,yy-53,554,106,28,gold)
   label(d,366,yy-4,'Seleção da Boa',53,ink,435)
   d.line([(95,yy),(112,yy+15),(144,yy-21)],fill=red,width=10,joint='curve')
   lines=[['A gente escolhe','a dedo'],['e te mostra','como funciona,'],['pra você comprar','sem surpresa.']][j]
   for q,line in enumerate(lines):
    ft=font(78,'Black')
    d.text((517,1370+q*105+round(25*(1-ease(u*6)))),line,font=ft,fill='white' if not q else gold,stroke_width=6,stroke_fill='#241919',anchor='mm')
   yield im
  if speed:cap.release()
def build(i):
 cut,cta,gain=params[i];split=math.ceil((cta-.04)*24);key=shots[i][0]
 v=cv2.VideoCapture(f'{i}-visual.mp4');end=(v.get(7)+N)/24;v.release()
 filters=f"""[0:v]split[va][vb];[va]trim=end_frame={split},setpts=PTS-STARTPTS[a];[vb]trim=start_frame={split},setpts=PTS-STARTPTS[b];[1:v]format=yuv420p,setsar=1[ins];[a][ins][b]concat=n=3:v=1:a=0[v];
 [2:a]aresample=48000,asplit[x][y];[x]atrim=end={cut},asetpts=PTS-STARTPTS,afade=t=out:st={cut-.012}:d=.012[x1];[y]atrim=start={cut},asetpts=PTS-STARTPTS,afade=t=in:d=.012[y1];
 [3:a]volume={gain}dB,apad,atrim=duration={dur},asetpts=PTS-STARTPTS[sig];
 [x1][sig][y1]concat=n=3:v=0:a=1,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,apad,atrim=duration={end}[voice];
 [4:a]loudnorm=I=-31:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.13,afade=t=out:st={end-1.05}:d=1[m];[voice][m]amix=inputs=2:duration=first:normalize=0,asetpts=N/SR/TB,apad,atrim=duration={end},asplit[av][mp]""".replace('d=.012','d=0.012')
 cmd=f'ffmpeg -y -v error -i {i}-visual.mp4 -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i {i}.mp3 -i'.split()+[str(sig),'-i','m.mp3','-filter_complex',filters,'-map','[v]','-map','[av]']+'-c:v libx264 -threads 4 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart'.split()+[str(out/(key+'.mp4')),'-map','[mp]','-b:a','192k',str(out/'audio'/(key+'.mp3'))]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for im in insert(i):proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':
 for i in map(int,sys.argv[1:]):build(i)
