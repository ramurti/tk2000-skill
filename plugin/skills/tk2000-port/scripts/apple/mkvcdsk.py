#!/usr/bin/env python3
"""O disco do VisiCalc para o TK2000 (opção A da entrega): dá a partida sozinho (CALL 49408, ou ao
ligar o TK2000 com a interface) e guarda planilhas.

Trilha 0: o carregador de boot (src/boot.s, tools/mkdsk.py da skill); trilhas 1+: a imagem da fita
(build/vctk.bin, de $0800, partida em $7700, TkBoot); trilha 17: o catálogo vazio do DOS 3.3, como
o /SI do próprio VisiCalc o grava (conferido byte a byte contra um /SI no emulador), com as trilhas
do programa marcadas como ocupadas no mapa do VTOC: o VisiCalc e o TKDOS gravam nas outras.

    mkvcdsk.py OUT.dsk
"""
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TRACK = 17 * 16 * 256


def catalog(used_tracks):
    """a trilha 17 como o /SI do VisiCalc a deixa (VTOC no setor 0, catálogo nos setores 15..1)"""
    t = bytearray(16 * 256)
    v = t[0:256]
    v[0x01:0x04] = bytes([17, 15, 3])           # o primeiro setor do catálogo, versão do DOS
    v[0x06] = 254                               # volume
    v[0x27] = 122                               # pares T/S por setor de lista
    v[0x30:0x32] = bytes([0xFF, 0xF8])          # (o que o /SI deixa)
    v[0x34:0x38] = bytes([35, 16, 0x00, 0x01])  # trilhas, setores, bytes por setor
    for tr in range(36):                       # (o /SI marca também uma "trilha 35")
        if tr not in used_tracks:
            v[0x38 + 4 * tr:0x3A + 4 * tr] = b'\xFF\xFF'
    t[0:256] = v
    for s in range(15, 1, -1):                  # o encadeamento: 15 -> 14 -> ... -> 1
        t[s * 256 + 1:s * 256 + 3] = bytes([17, s - 1])
    return bytes(t)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    py = sys.executable
    r = subprocess.run([py, os.path.join(ROOT, 'tools', 'mkdsk.py'), out,
                        os.path.join(ROOT, 'build', 'vctk.bin') + '@0800', '7700'],
                       check=True, capture_output=True, text=True)
    print(r.stdout.strip())
    pages = (os.path.getsize(os.path.join(ROOT, 'build', 'vctk.bin')) + 255) // 256
    last = (pages + 15) // 16                   # a última trilha do programa
    assert last < 17
    d = bytearray(open(out, 'rb').read())
    d[TRACK:TRACK + 16 * 256] = catalog(set(range(0, last + 1)) | {17})
    open(out, 'wb').write(d)
    free = 35 - (last + 1) - 1
    print('%s: catálogo vazio na trilha 17; trilhas 0-%d ocupadas, %d livres (%d setores)' %
          (out, last, free, free * 16))


if __name__ == '__main__':
    main()
