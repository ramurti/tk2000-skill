#!/usr/bin/env python3
"""Monta o filme: cada quadro do emulador (build/filme/video.rgb, 280x192 RGB, 31,25 por segundo)
dentro do monitor da foto do TK2000 (a mesma conta do emulador com a moldura, WindowSDL.cpp), com as
teclas apertadas acesas (build/filme/teclas.json), e passa para o ffmpeg com o som do emulador.

    compor.py SAIDA.mp4 [--quadro N]   (--quadro: só um quadro em build/filme/quadro.png, para conferir)
"""
import json, os, subprocess, sys
from PIL import Image, ImageChops, ImageDraw, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from teclado import KEYS

FRAME = os.path.expanduser('~/code/tk2000/emulador-tk2000/res/tk2000-frame.png')
D = 'build/filme'
W, H = 280, 192
FPS = 1000 / 32.0                   # MS_TO_RUN

frame = Image.open(FRAME).convert('RGBA')
FW, FH = frame.size
alpha = frame.getchannel('A')
gx0, gy0, gx1, gy1 = alpha.point(lambda a: 255 if a < 128 else 0).getbbox()
gw, gh = gx1 - gx0, gy1 - gy0
pic = (gx0 + gw * 6 // 100, gy0 + gh * 7 // 100, gw * 88 // 100, gh * 86 // 100)
OUTH = FH - FH % 2

# fundo: o vidro escuro e a foto por cima (fora do vidro nada muda de um quadro para outro)
bg = Image.new('RGBA', (FW, FH), (0, 0, 0, 255))
ImageDraw.Draw(bg).rectangle((gx0, gy0, gx1 - 1, gy1 - 1), fill=(16, 20, 18, 255))
base = Image.alpha_composite(bg, frame).convert('RGB')
glass = (gx0, gy0, gx1, gy1)
glass_bg = bg.crop(glass)
glass_fr = frame.crop(glass)

# a tecla acesa: mais clara, um pouco âmbar, com cantos arredondados
lit = {}
for k, b in KEYS.items():
    reg = base.crop(b)
    hi = ImageEnhance.Brightness(reg).enhance(1.9)
    hi = Image.blend(hi, Image.new('RGB', reg.size, (255, 176, 70)), 0.28)
    mask = Image.new('L', reg.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, reg.size[0] - 1, reg.size[1] - 1), 6, fill=255)
    lit[k] = (hi, mask)

info = json.load(open(D + '/teclas.json'))
keys = info['keys']


def compose(raw, t):
    scr = Image.frombytes('RGB', (W, H), raw).resize((W * 2, H * 2), Image.NEAREST)
    scr = scr.resize(pic[2:], Image.BILINEAR)
    g = glass_bg.copy().convert('RGB')
    px, py = pic[0] - gx0, pic[1] - gy0
    region = g.crop((px, py, px + pic[2], py + pic[3]))
    g.paste(ImageChops.add(region, scr), (px, py))
    g = Image.alpha_composite(g.convert('RGBA'), glass_fr).convert('RGB')
    out = base.copy()
    out.paste(g, glass[:2])
    for name, t0, t1 in keys:
        if t0 <= t < t1 and name in lit:
            hi, mask = lit[name]
            out.paste(hi, KEYS[name][:2], mask)
    return out.crop((0, 0, FW, OUTH))


def main():
    out = sys.argv[1]
    f = open(D + '/video.rgb', 'rb')
    n = os.path.getsize(D + '/video.rgb') // (W * H * 3)
    if '--quadro' in sys.argv:
        i = int(sys.argv[sys.argv.index('--quadro') + 1])
        f.seek(i * W * H * 3)
        compose(f.read(W * H * 3), i / FPS).save(D + '/quadro.png')
        return
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error',
                           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (FW, OUTH),
                           '-framerate', '125/4', '-i', '-', '-i', D + '/som.wav',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p',
                           '-r', '30', '-c:a', 'aac', '-b:a', '96k', '-shortest', '-movflags', '+faststart',
                           out], stdin=subprocess.PIPE)
    for i in range(n):
        raw = f.read(W * H * 3)
        ff.stdin.write(compose(raw, (i + 1) / FPS).tobytes())
        if i % 1000 == 0:
            print('%d/%d' % (i, n), flush=True)
    ff.stdin.close()
    ff.wait()
    print('ok', out)


main()
