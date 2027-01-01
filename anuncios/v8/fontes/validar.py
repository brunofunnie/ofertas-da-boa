from editar import *
grid=Image.new('RGB',(980,500))
def pcm(f):return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',f,'-vn','-ar','6000','-ac','1','-f','f32le','-']),np.float32)
ref=pcm(sig);ref=ref/np.linalg.norm(ref)
for row,i in enumerate([0,16]):
 f='../'+names[i]+'.mp4';s=pcm(f);L=len(ref);z=np.fft.irfft(np.fft.rfft(s)*np.conj(np.fft.rfft(ref,len(s))),len(s))[:len(s)-L];p=np.argmax(z);print(i,p/6000,z[p]/np.linalg.norm(s[p:p+L]),len(s)/6000)
 assert abs(p/6000-cuts[i])<.02
 cap=cv2.VideoCapture(f);assert abs(cap.get(7)/24-len(s)/6000)<.05
 for k,t in enumerate([1.15,6.93,10.41,12.42,14.55,17.64,20.9]):
  cap.set(1,round(t*24));ok,b=cap.read();assert ok
  grid.paste(Image.fromarray(cv2.resize(b,(140,250),interpolation=cv2.INTER_AREA)[:,:,::-1]),(k*140,row*250))
grid.save('../previa.jpg',quality=95)
