#!/usr/bin/env python3
"""A tela de texto do Apple II ($0400-$07FF, 40 x 24) como texto e como imagem, com a fonte da ROM
de vídeo do Apple II+ (Apple2_Video.rom do AppleWin: 8 bytes por caractere, bit 6 = ponto da
esquerda, índice = código & $3F). Códigos $00-$3F inversos, $40-$7F piscando (desenhados
inversos), $80-$FF normais.

    a2text.py TEXTO.bin [SAIDA.png]     (TEXTO.bin: os 1024 bytes de $0400, ou 48K a partir de $0000)
"""
import os
import sys
from PIL import Image

ROM = os.path.expanduser('~/code/tk2000/AppleWin/resource/Apple2_Video.rom')


def row_addr(r):
    return (r & 7) * 128 + (r >> 3) * 40          # deslocamento a partir de $0400


def text_lines(page):
    """page: 1024 bytes de $0400; devolve 24 linhas de 40 caracteres (inversos em minúsculas)"""
    out = []
    for r in range(24):
        s = ''
        for c in page[row_addr(r):row_addr(r) + 40]:
            ch = chr((c & 0x3F) ^ 0x20 | 0x20) if (c & 0x3F) >= 0x20 else chr((c & 0x3F) | 0x40)
            s += ch.lower() if c < 0x80 and ch.isalpha() else ch
        out.append(s)
    return out


def text_img(page, scale=2):
    rom = open(ROM, 'rb').read()
    img = Image.new('L', (280, 192))
    px = img.load()
    for r in range(24):
        for col, c in enumerate(page[row_addr(r):row_addr(r) + 40]):
            g = rom[(c & 0x3F) * 8:(c & 0x3F) * 8 + 8]
            inv = c < 0x80
            for y in range(8):
                for x in range(7):
                    on = (g[y] >> (6 - x)) & 1
                    px[col * 7 + x, r * 8 + y] = 255 if on ^ inv else 0
    return img.resize((280 * scale, 192 * scale), Image.NEAREST) if scale > 1 else img


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    page = d[0x400:0x800] if len(d) > 1024 else d
    print('\n'.join(text_lines(page)))
    if len(sys.argv) > 2:
        text_img(page).save(sys.argv[2])
