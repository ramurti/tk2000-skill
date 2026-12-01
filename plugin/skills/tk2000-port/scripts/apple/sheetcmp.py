#!/usr/bin/env python3
"""Compara a planilha do VisiCalc num despejo do emulador sem janela (build/run ... -m 6E20:2
-m 766F:2 -m 76A8:10584 -m SheetStart:(até $FFFF): as variáveis e as duas partes da planilha no TK2000) com a
planilha lógica do Apple gravada pelo lockstep (vclockstep.py -d ARQ). As células e o índice não
dependem da largura da tela: o porte de 56 colunas no emulador e o Apple têm de ter os mesmos bytes
no índice ($76A8 até o fim, $6E20), nas células ocupadas (blocos de 8 bytes com o bit 0 do primeiro
byte zerado) e na marca dos blocos livres (o resto de um bloco livre é lixo da memória).

    sheetcmp.py DESPEJO.txt APPLE.bin
"""
import re
import sys

mem = {}
for line in open(sys.argv[1]).read().splitlines():
    m = re.match(r'\s*\[([0-9A-F]{4})\]((?: [0-9A-F]{2})+)', line)
    if m:
        a = int(m.group(1), 16)
        for i, b in enumerate(m.group(2).split()):
            mem[a + i] = int(b, 16)
raw = open(sys.argv[2], 'rb').read()
idx_end, cells = raw[0] | raw[1] << 8, raw[2] | raw[3] << 8
ap = raw[4:]
DELTA = int(re.search(r'^al ([0-9A-F]+) \.SheetStart$', open('build/vctk.lbl').read(), re.M).group(1), 16) - 0xA000
TOP = 0x76A8 + len(ap) - 8


def tk(L):
    return mem[L if L < 0xA000 else L + DELTA]


out = []
if (mem[0x6E20] | mem[0x6E21] << 8, mem[0x766F] | mem[0x7670] << 8) != (idx_end, cells):
    out.append('fim do índice / começo das células: Apple $%04X/$%04X, TK2000 $%04X/$%04X' % (
        idx_end, cells, mem[0x6E20] | mem[0x6E21] << 8, mem[0x766F] | mem[0x7670] << 8))
for L in range(0x76A8, idx_end):
    if tk(L) != ap[L - 0x76A8]:
        out.append('índice $%04X: Apple %02X, TK2000 %02X' % (L, ap[L - 0x76A8], tk(L)))
used = free = 0
for B in range(cells, TOP, 8):
    a0 = ap[B - 0x76A8]
    n = 1 if a0 & 1 else 8
    if a0 & 1:
        free += 1
    else:
        used += 1
    for L in range(B, B + n):
        if tk(L) != ap[L - 0x76A8]:
            out.append('célula $%04X: Apple %02X, TK2000 %02X' % (L, ap[L - 0x76A8], tk(L)))
print('índice $76A8-$%04X, %d blocos ocupados, %d livres: %d diferenças' % (idx_end, used, free, len(out)))
for x in out[:20]:
    print('  ', x)
