from editar import *
import hashlib
grid=Image.new('RGB',(1080,960))
for col,i in enumerate(codes):
 key=shots[i][0]+'.mp4'
 def audio(f):return subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-map','0:a','-c','copy','-f','hash','-'])
 f=out/key;old=out.parent/'v4'/key
 assert audio(f)==audio(old)
 cap=cv2.VideoCapture(str(f));base=cv2.VideoCapture(str(old))
 assert cap.get(7)==base.get(7)
 start=math.ceil((params[i][1]-.04)*24)
 for row,num in enumerate([start+60,start+N+31]):
  cap.set(1,num);ok,b=cap.read();assert ok
  grid.paste(Image.fromarray(cv2.cvtColor(cv2.resize(b,(270,480),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)),(270*col,480*row))
 print(key,int(cap.get(7)),codes[i])
 cap.release();base.release()
grid.save(out/'previa.jpg',quality=95)
