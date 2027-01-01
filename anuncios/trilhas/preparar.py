from pathlib import Path
import subprocess as sp, json, concurrent.futures, re
base=Path(__file__).resolve().parent
def norm(f,lu):
    opts=f'loudnorm=I={lu}:TP=-2:LRA=7'
    p=sp.run(['ffmpeg','-hide_banner','-i',str(f),'-af',opts+':print_format=json','-f','null','-'],stderr=sp.PIPE,text=True,check=True)
    m=json.loads(p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}')+1])
    return opts+f":measured_I={m['input_i']}:measured_LRA={m['input_lra']}:measured_TP={m['input_tp']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000"
def make(f):
    voice=base.parent/'assinatura'/'marca-e-curadoria.wav'
    loop=base/'instrumentais'/f.name
    sample=base/'com-voz'/f.name
    cmd=['ffmpeg','-v','error','-y','-i',str(f)]
    sp.run(cmd+['-af',norm(f,-16),'-ar','48000','-ac','2','-b:a','192k',str(loop)],check=True)
    mix=f'[0:a]atrim=duration=11,loudnorm=I=-31:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.1,afade=t=out:st=10:d=1[m];[1:a]pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,adelay=960:all=1[v];[m][v]amix=inputs=2:duration=first:normalize=0'
    sp.run(cmd+['-i',str(voice),'-filter_complex',mix,'-ar','48000','-ac','2','-b:a','192k',str(sample)],check=True)
    levels=[]
    for path in (loop,sample):
        s=sp.run(['ffmpeg','-i',str(path),'-af','ebur128=peak=true','-f','null','-'],stderr=sp.PIPE,text=True,check=True).stderr.split('Summary:')[-1]
        levels.append(re.findall(r'(?:I:|Peak:)\s+(-?[\d.]+)',s))
    print(f.name,levels,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    list(pool.map(make,sorted((base/'originais').glob('*.mp3'))))
