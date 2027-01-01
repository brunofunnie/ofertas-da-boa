from pathlib import Path
import subprocess,sys,math,io,re
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
base=root.parent/'v4'
itens=[('01-impressora','00139',12.027),('02-temporizador','00141',10.453),('03-espremedor','00136',10.80),('05-extratora','00125',10.36)]
def placa(code):
 im=Image.new('RGBA',(1080,520));d=ImageDraw.Draw(im)
 def txt(x,y,line,size,c,style='Black'):
  font=ImageFont.truetype('/usr/share/fonts/google-noto/NotoSans-'+style+'.ttf',size)
  d.text((x,y),line,font=font,fill=c,anchor='mm')
 d.rounded_rectangle((52,207,927,486),40,fill='#86201c')
 txt(490,250,'Pra achar rápido no site,',48,'#fff9ed','Bold')
 txt(490,305,'digite este código',50,'#fff9ed')
 d.rounded_rectangle((86,351,893,463),56,fill='#ffcb49')
 d.ellipse((267,378,311,422),outline='#3a1416',width=8)
 d.line((304,416,326,438),fill='#3a1416',width=9)
 for n,digit in enumerate(code):txt(399+66*n,401,digit,89,'#3a1416')
 b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
def render(item):
 key,code,cta=item
 first=math.ceil((cta-.04)*24)
 cmd=['ffmpeg','-y','-v','error','-i',str(base/(key+'.mp4')),'-f','image2pipe','-c:v','png','-i','-','-filter_complex',f"[0:v][1:v]overlay=0:0:enable='gte(n,{first})'[v]",'-map','[v]','-map','0:a','-c:a','copy','-c:v','libx264','-threads','5','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(root/(key+'.mp4'))]
 subprocess.run(cmd,input=placa(code),check=True)
if __name__=='__main__':
 from concurrent.futures import ThreadPoolExecutor
 with ThreadPoolExecutor(2) as executor:list(executor.map(render,itens))
