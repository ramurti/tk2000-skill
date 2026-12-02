#!/usr/bin/env python3
"""Lê o texto de uma captura do emulador (.ppm/.png, 280x192) da tela de 56 colunas do VisiCalc:
cada célula de 5x8 pontos comparada com a fonte 5x8 (a do src/font56.inc); o vídeo inverso sai em
minúsculas. Para conferir mensagens e telas sem ler as imagens.

    scrtext.py CAPTURA [...]
"""
import os
import sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FNT = os.path.expanduser('~/code/tk2000/vi65-tk2000/vi65/font5x8.fnt')


def glyphs():
    f = open(FNT, 'rb').read()[2:]
    g = {}
    for i in range(64):
        a = i if i >= 0x20 else i + 0x40
        rows = tuple(sum(1 << px for px in range(5) if f[8 * a + y] >> (7 - px) & 1) for y in range(8))
        g.setdefault(rows, chr(a))
    return g


G = glyphs()


def text(path):
    im = Image.open(path).convert('L')
    px = im.load()
    out = []
    for r in range(24):
        line = ''
        for c in range(56):
            rows = tuple(sum(1 << x for x in range(5) if px[c * 5 + x, r * 8 + y] > 128) for y in range(8))
            inv = tuple(v ^ 0x1F for v in rows)
            if rows in G:
                line += G[rows]
            elif inv in G:
                line += G[inv].lower() if G[inv].isalpha() else G[inv]
            else:
                line += '?'
        out.append(line.rstrip())
    return out


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print('==', p)
        print('\n'.join(text(p)[:4]))
