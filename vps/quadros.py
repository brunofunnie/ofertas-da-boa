"""Gera até cinco fotos candidatas a partir de um arquivo local autorizado."""
import argparse
import json
from pathlib import Path
import subprocess


def extrair(video, destino):
    video = video.resolve(strict=True)
    if not video.is_file():
        raise ValueError('Use um vídeo local.')
    destino.mkdir(parents=True, exist_ok=False)
    # Dez amostras por intervalo. thumbnail escolhe uma representativa.
    duracao = float(subprocess.check_output([
        'ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-show_entries',
        'format=duration', '-of', 'csv=p=0', str(video)], timeout=30))
    janela = min(120, duracao)
    if not janela > 0:
        raise ValueError('Duração inválida.')
    filtro = (f'fps={50/janela},scale=1280:1280:force_original_aspect_ratio=decrease,'
              'format=yuv420p,thumbnail=10,mpdecimate')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-protocol_whitelist','file',
                    '-i',str(video),'-an','-t',str(janela),'-vf',filtro,'-fps_mode','vfr',
                    '-frames:v','5','-c:v','libwebp','-quality','87',str(destino/'foto-%02d.webp')],
                   check=True, timeout=240)
    fotos = sorted(p.name for p in destino.glob('*.webp'))
    if not fotos:
        raise ValueError('Não foi possível extrair fotos.')
    (destino/'origem.json').write_text(json.dumps({'arquivo':video.name,'fotos':fotos,
        'revisar':'Verificar foco, identidade, crédito e permissão antes de usar.'},ensure_ascii=False))
    return fotos


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('destino', type=Path)
    args = parser.parse_args()
    print(extrair(args.video,args.destino))
