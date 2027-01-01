"""Recria os pacotes da receita com os arquivos locais do projeto."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from shutil import copyfile

ads = Path(__file__).resolve().parent
root = ads.parent
skill = root / '.agents/skills/ofertas-da-boa'
assets = skill / 'assets'
skip = {'.venv', '.ruff_cache', '__pycache__', '.DS_Store'}


def files(folder):
    for item in sorted(folder.iterdir()):
        if item.name in skip or item.name.startswith('._'):
            continue
        if item.is_symlink():
            raise ValueError(f'Arquivo externo ao pacote: {item}')
        if item.is_dir():
            yield from files(item)
        else:
            yield item


def pack(name, paths, base):
    output = ads / name
    temp = output.with_suffix('.zip.tmp')
    with ZipFile(temp, 'w', ZIP_DEFLATED, compresslevel=2) as z:
        for p in paths:
            for f in files(p) if p.is_dir() else [p]:
                z.write(f, f.relative_to(base))
    with ZipFile(temp) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(bad)
    temp.replace(output)
    print(output.name)


if __name__ == '__main__':
    for name in ('marca-e-curadoria.wav', 'marca-e-curadoria.srt', 'marca.json'):
        copyfile(ads / 'assinatura' / name, assets / name)
    copyfile(ads / 'v8/fontes/m.mp3', assets / 'trilha.mp3')
    for n in range(1, 11):
        track, = (ads / 'trilhas/instrumentais').glob(f'{n:02}-*.mp3')
        copyfile(track, assets / 'trilhas' / track.name)
    pack('receita-ofertas-da-boa.zip', [skill], skill.parent)
    pack('kit-ofertas-da-boa.zip', [root / 'AGENTS.md', skill, ads / 'README.md',
         Path(__file__).resolve(), ads / 'assinatura', ads / 'trilhas',
         ads / 'v8', ads / 'v3/audio/vozes'], root)
