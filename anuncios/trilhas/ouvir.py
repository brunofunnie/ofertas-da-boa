from pathlib import Path
import base64,json,subprocess
files=[["Sol na varanda","01-sol-na-varanda.mp3"],["Café passado","02-cafe-passado.mp3"],["Brisa de domingo","03-brisa-de-domingo.mp3"],["Passo leve","04-passo-leve.mp3"],["Manhã clara","05-manha-clara.mp3"],["Janela aberta","06-janela-aberta.mp3"],["Pé na areia","07-pe-na-areia.mp3"],["Fim de tarde","08-fim-de-tarde.mp3"],["Pausa pro café","09-pausa-pro-cafe.mp3"],["Boa de ouvir","10-boa-de-ouvir.mp3"]]
tracks=[]
for title,f in files:
 tracks.append([title]+['data:audio/mpeg;base64,'+base64.b64encode((Path(path)/f).read_bytes()).decode() for path in ('instrumentais','com-voz')])
html="""<!doctype html><html lang="pt-BR"><meta charset=utf-8><meta name="viewport" content="width=device-width, initial-scale=1"><title>Ofertas da Boa • Trilhas</title>
<style>*{box-sizing:border-box}body{margin:0;background:#fff9ed;color:#451c18;font:16px system-ui}main{max-width:720px;margin:auto;padding:22px 14px}header{background:#85201c;padding:22px;border-radius:22px;color:#fff9ed;position:sticky;top:0}small{color:#ffcb49;font-weight:800;letter-spacing:1px}h1{font-size:25px;margin:8px 0 4px}p{font-size:14px;margin:6px 0 18px}audio{width:100%;display:block}section{display:flex;align-items:center;gap:8px;padding:13px 4px;border-bottom:1px solid #eadbc8}b{flex:1;font-size:15px}button{font:600 14px system-ui;background:#f6e8d4;border:0;padding:12px 15px;border-radius:20px;color:#651c15;cursor:pointer}button.on{background:#ffcb49}button:hover{outline:2px solid #85201c}i{font:600 13px system-ui;color:#9e5246;margin-right:5px}@media(max-width:500px){b{font-size:13px}button{padding:10px 8px;font-size:12px}section{gap:4px}i{display:none}}</style>
<main><header><small>OFERTAS DA BOA • TRILHAS</small><h1 id="title"></h1><p id="subtitle"></p><audio controls id="player"></audio></header><div id="rows"></div><p>A próxima faixa toca no mesmo modo. Use o controle de volume do aparelho para ajustar a escuta.</p></main>
<script>
const tracks=TRACKS, player=document.getElementById('player'), buttons=[];let current=0,mode=1;
function pick(i,m,play=true){current=i;mode=m;document.getElementById('title').textContent=String(i+1).padStart(2,'0')+' · '+tracks[i][0];document.getElementById('subtitle').textContent=m==1?'Instrumental · 25 segundos':'Com Maria Júlia · 11 segundos';player.src=tracks[i][m];buttons.forEach((b,n)=>{b.classList.toggle('on',n==2*i+m-1);b.setAttribute('aria-pressed',n==2*i+m-1)});if(play)player.play()}
tracks.forEach(([name],i)=>{let row=document.createElement('section');row.innerHTML='<i>'+String(i+1).padStart(2,'0')+'</i><b>'+name+'</b>';['Instrumental','Com voz'].forEach((x,k)=>{let b=document.createElement('button');b.textContent=x;b.setAttribute('aria-label',name+' '+x);buttons.push(b);b.onclick=()=>pick(i,k+1);row.append(b)});document.getElementById('rows').append(row)});player.onended=()=>{if(current<9)pick(current+1,mode)};pick(0,1,false)
</script></html>"""
Path('ouvir.html').write_text(html.replace('TRACKS',json.dumps(tracks)))
for folder,name in [('instrumentais','dez-trilhas'),('com-voz','dez-previas')]:
 args=sum((['-i',folder+'/'+f] for _,f in files),[])
 subprocess.run(['ffmpeg','-y','-v','error',*args,'-filter_complex',''.join(f'[{i}:a]' for i in range(10))+'concat=n=10:v=0:a=1[a]','-map','[a]','-b:a','192k',name+'.mp3'],check=True)
