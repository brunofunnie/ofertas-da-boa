from pathlib import Path
import json, os, argparse

assets = Path(__file__).resolve().parents[1] / "assets"
from PIL import Image, ImageDraw, ImageFont
import cv2, numpy as np, io, cairosvg, math, subprocess, sys, functools

cv2.setNumThreads(2)
cream = "#fff9ed"
gold = "#ffcb49"
red = "#86201c"
ink = "#3a1416"
logo = Image.open(
    io.BytesIO(
        cairosvg.svg2png(
            url=str(assets / "logo-inversa.svg"), output_width=360, output_height=69
        )
    )
)


@functools.lru_cache(None)
def font(n, b):
    return ImageFont.truetype(str(assets / "fontes" / f"NotoSans-{b}.ttf"), n)


def label(d, x, y, s, n, c=ink, w=915, b="Black"):
    while font(n, b).getlength(s) > w:
        n -= 1
    d.text((x, y), s, font=font(n, b), anchor="mm", fill=c)


def box(d, x, y, w, h, r, c):
    d.rounded_rectangle((x, y, x + w, y + h), r, fill=c)


def header(im, code):
    d = ImageDraw.Draw(im)
    box(d, 505, 73, 475, 176, 32, red)
    label(d, 742, 99, "Pra achar rápido no site,", 32, cream, 436, "Bold")
    label(d, 742, 139, "digite este código", 33, cream, 430)
    box(d, 530, 166, 425, 70, 35, gold)
    d.ellipse((609, 182, 637, 210), outline=ink, width=5)
    d.line((633, 206, 648, 221), fill=ink, width=6)
    if len(code) != 5:
        label(d, 785, 198, code, 48, ink, 285)
        return im
    for n, digit in enumerate(code):
        label(d, 688 + n * 43, 198, digit, 54, ink)
    return im


sig = assets / "marca-e-curadoria.wav"
extra = 3.875
intro = json.loads((assets / "marca.json").read_text())
brand = [
    "A gente escolhe a dedo",
    "e te mostra como funciona,",
    "pra você comprar sem surpresa.",
]
shadow = Image.fromarray(
    np.tile(
        np.uint8(
            np.interp(
                np.arange(1920), [0, 460, 1080, 1500, 1920], [163, 0, 0, 160, 207]
            )
        )[:, None],
        (1, 1080),
    )
)
dark = Image.new("RGB", shadow.size, "#10090b")


def caption(d, words, active, dy):
    ft = font(72, "Black")

    def size(a):
        return ft.getlength(" ".join(a))

    rows = [words]
    if size(words) > 831 and len(words) > 1:
        ix = min(
            range(1, len(words)), key=lambda n: abs(size(words[:n]) - size(words[n:]))
        )
        rows = [words[:ix], words[ix:]]
    while max(map(size, rows)) > 854:
        ft = font(ft.size - 1, "Black")
    n = 0
    for r, row in enumerate(rows):
        x = 518 - size(row) / 2
        for word in row:
            d.text(
                (x, 1470 - 99 * (len(rows) - 1 - r) + dy),
                word,
                font=ft,
                anchor="lm",
                fill=gold
                if active == n or (active < 0 and r == len(rows) - 1)
                else "white",
                stroke_width=6,
                stroke_fill="#261818",
            )
            x += size([word + " "])
            n += 1


def run(folder, proof):
    os.chdir(folder)
    cfg = json.loads(Path("anuncio.json").read_text())
    a = json.loads(Path("palavras.json").read_text())
    cut = cfg["assinatura"]
    end = cfg["duracao"]
    sc = cfg["tomadas"]
    groups = cfg["legendas"]
    code = cfg["codigo"]
    if not isinstance(code, str) or not code.isalnum():
        raise ValueError("Confira o código no catálogo e salve como texto")
    if not 18 <= end <= 25 or not 6 <= len(sc) <= 10 or sc[0][0] != 0:
        raise ValueError("Confira duração, número de tomadas e início em zero")
    if not 0 < cut < end - 8.775:
        raise ValueError("Reserve espaço para a assinatura e a chamada final")
    cap = cv2.VideoCapture("video.mp4")
    fps = cap.get(5)
    if not cap.isOpened() or not fps:
        raise ValueError("Confira video.mp4")
    for n, (t, b, e, x, y, z) in enumerate(sc):
        if not (
            0 <= b < e <= cap.get(7) / fps + 0.001
            and 0 <= x <= 1
            and 0 <= y <= 1
            and z >= 1
            and t < end
            and (not n or t > sc[n - 1][0])
        ):
            raise ValueError(f"Tomada inválida {n + 1}")
    ordered = sorted(sc, key=lambda row: row[1])
    if any(v[2] > w[1] for v, w in zip(ordered, ordered[1:])):
        raise ValueError("As tomadas reutilizam o mesmo trecho")
    ct = next(n for n, w in enumerate(a) if w["start"] >= cut)
    if (
        not groups
        or groups[0] != 0
        or groups != sorted(set(groups))
        or groups[-1] >= ct
    ):
        raise ValueError("Revise os índices das legendas")
    if a[-1]["end"] + 8.775 > end:
        raise ValueError("A chamada final ficaria cortada")
    prev = -1
    pic = None

    def frame(t):
        nonlocal prev, pic
        j = max(n for n, row in enumerate(sc) if row[0] <= t)
        start, b, e, x, y, zoom = sc[j]
        p = (t - start) / ((sc[j + 1][0] if j + 1 < len(sc) else end) - start)
        pos = int((b + (e - b) * p) * fps)
        if j != prev:
            cap.set(1, pos)
            prev = j
        while int(cap.get(1)) <= pos:
            ok, pic = cap.read()
            assert ok
        h, w = pic.shape[:2]
        s = max(1920 / h, 1080 / w) * zoom * (1 + 0.055 * (p if j % 2 else 1 - p))
        dx = np.clip(540 - w * x * s, 1080 - s * w, 0)
        dy = np.clip(960 - h * y * s, 1920 - s * h, 0)
        raw = cv2.warpAffine(pic, np.array([[s, 0, dx], [0, s, dy]]), (1080, 1920))
        im = Image.composite(
            dark, Image.fromarray(cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)), shadow
        )
        im.paste(logo, (62, 126), logo)
        d = ImageDraw.Draw(im)
        if t < cut:
            s = cfg["abertura"] if t < 2.45 else cfg["produto"]
            c = gold if t < 2.45 else red
            ft = font(60, "Black")
            tw = min(890, round(ft.getlength(s)) + 65)
            box(d, 62, 232, tw, 105, 28, c)
            label(d, 62 + tw / 2, 279, s, 60, ink if c == gold else cream)
            n = max(l for l in groups if l == 0 or a[l]["start"] <= t + 0.055)
            r = next((l for l in groups if l > n), ct)
            words = [w["text"].replace("Uáp", "WAP") for w in a[n:r]]
            active = max(0, sum(w["start"] <= t + 0.055 for w in a[n:r]) - 1)
            caption(
                d,
                words,
                active,
                round(16 * max(0, 1 - (t + 0.055 - a[n]["start"]) * 7)),
            )
        else:
            header(im, code)
            u = t - cut
            if u < extra:
                words = intro[:5] if u < 1.44 else intro[5:]
                caption(
                    d,
                    [w["text"] for w in words],
                    max(0, sum(w["start"] <= u + 0.045 for w in words) - 1),
                    0,
                )
            elif u < extra + 4.9:
                u -= extra
                caption(d, brand[0 if u < 1.4 else 1 if u < 3 else 2].split(), -1, 0)
            else:
                box(d, 219, 1392, 598, 110, 55, gold)
                label(d, 518, 1442, "Clique no link da bio", 47, ink, 540)
        return im

    if proof:
        out = Image.new("RGB", (150 * len(sc), 266))
        for k, row in enumerate(sc):
            out.paste(
                frame((row[0] + (sc[k + 1][0] if k + 1 < len(sc) else end)) / 2).resize(
                    (150, 266)
                ),
                (150 * k, 0),
            )
        out.save("previa.jpg")
        return
    delay = round(cfg["efeito"] * 1000)
    track = str(cfg.get("trilha", "00"))
    if track == "00":
        music = assets / "trilha.mp3"
        tempo = min(1, 19.75 / end)
    else:
        music = next((assets / "trilhas").glob(f"{int(track):02d}-*.mp3"))
        tempo = 1
    effect_duration = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                "efeito.wav",
            ]
        )
    )
    mix = f"""[1:a]aresample=48000,asplit[x][y];[x]atrim=end={cut},afade=t=out:st={cut - 0.014}:d=0.014,asetpts=PTS-STARTPTS[l];[y]atrim=start={cut},asetpts=PTS-STARTPTS,afade=t=in:d=0.015[r];
 [2:a]volume=-2.4dB,asetpts=PTS-STARTPTS[s];[l][s][r]concat=n=3:v=0:a=1,pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-2:LRA=8,aresample=48000,asetpts=N/SR/TB,apad,atrim=duration={end}[voice];
 [3:a]atempo={tempo},loudnorm=I=-31:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.12,afade=t=out:st={end - 1.4}:d=1.36[m];
 [4:a]loudnorm=I=-30:TP=-8:LRA=7,aresample=48000,afade=t=in:d=0.08,afade=t=out:st={max(0, effect_duration - 0.3)}:d=0.28,adelay={delay}:all=1[fx];
 [voice][m][fx]amix=inputs=3:duration=first:normalize=0,asplit[av][mp]"""
    cmd = (
        "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 24 -i - -i voz.mp3 -i".split()
        + [
            str(sig),
            "-i",
            str(music),
            "-i",
            "efeito.wav",
            "-filter_complex",
            mix,
        ]
        + "-map 0:v -map [av] -c:v libx264 -threads 4 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -ar 48000 -ac 2 -b:a 192k -movflags +faststart anuncio.mp4 -map [mp] -b:a 192k mix.mp3".split()
    )
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n in range(round(end * 24)):
            proc.stdin.write(frame(n / 24).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Falha na exportação")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", "anuncio.mp4", "-f", "null", "-"],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--previa", action="store_true")
    args = parser.parse_args()
    run(args.pasta, args.previa)
