#!/usr/bin/env python3
"""Uma Disk II para máquinas do py65 (Apple II ou TK2000), com leitura E gravação, no nível dos
nibbles e sem tempo: cada leitura do latch ($C08C,X) no modo de leitura dá o próximo nibble da
trilha; cada carga do latch no modo de gravação (escrita em $C08D,X ou $C08F,X com Q7 ligado)
grava um nibble na posição atual e avança. A trilha tem tamanho fixo e dá a volta. As fases do
motor de passo ($C080-$C087,X) movem a cabeça de meia em meia trilha, como no a2boot.py.

Serve para o lockstep de código que usa a RWTS (o mesmo código nos dois lados, as mesmas
leituras e gravações): o resultado é determinístico, mas não testa a temporização (para isso, o
emulador de verdade). No fim, decode() devolve a imagem .dsk (ordem DOS) a partir dos nibbles,
setor por setor (campo de endereço 4-e-4, campo de dados 6-e-2 com checksum).

    d = Disk2(open('x.dsk', 'rb').read())
    v = d.access(addr & 0xF, is_write, value)   # de dentro do read/write da máquina, no slot dela
    open('y.dsk', 'wb').write(d.decode())
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2boot import nib_track, P2D, WRITE_TABLE

READ_TABLE = {v: i for i, v in enumerate(WRITE_TABLE)}
EMU_DISK_CPP = os.path.expanduser('~/code/tk2000/emulador-tk2000/src/Disk.cpp')


def boot_rom(path=EMU_DISK_CPP):
    """a ROM de partida da interface (256 bytes, $Cn00): o VisiCalc (L1B92) e o DOS reconhecem
    uma Disk II pelos bytes $Cn01/03/05/07 = $20/$00/$03/$3C; tirada do Disk.cpp do emulador"""
    import re
    src = open(path).read()
    body = src[src.index('bootRom[256]'):]
    body = body[body.index('{') + 1:body.index('}')]
    rom = bytes(int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{2})', body))
    assert len(rom) == 256 and rom[1] == 0x20 and rom[3] == 0 and rom[5] == 3 and rom[7] == 0x3C
    return rom


class Disk2:
    def __init__(self, dsk, vol=254):
        self.tracks = [bytearray(nib_track(dsk, t, vol)) for t in range(35)]
        self.ht = 0                     # meia trilha
        self.pos = 0
        self.motor = False
        self.phases = 0
        self.q6 = False
        self.q7 = False
        self.written = 0                # nibbles gravados (estatística)

    def access(self, a, is_write=False, v=0):
        a &= 0x0F
        if a < 8:                       # fases do motor de passo
            p = a >> 1
            if a & 1:
                self.phases |= 1 << p
                d = (p - self.ht % 4) % 4
                if d == 1:
                    self.ht = min(69, self.ht + 1)
                elif d == 3:
                    self.ht = max(0, self.ht - 1)
            else:
                self.phases &= ~(1 << p)
            return 0
        if a == 8:
            self.motor = False
        elif a == 9:
            self.motor = True
        elif a in (0xA, 0xB):           # drive 1 / 2: uma só imagem
            pass
        elif a in (0xC, 0xD):
            self.q6 = a == 0xD
        else:
            self.q7 = a == 0xF
        tr = self.tracks[self.ht // 2]
        if is_write and a & 1 and self.q7 and self.q6:
            tr[self.pos] = v            # o latch carregado no modo de gravação: um nibble no disco
            self.pos = (self.pos + 1) % len(tr)
            self.written += 1
            return 0
        if a == 0xC and not self.q7:    # o latch de leitura: o próximo nibble
            r = tr[self.pos]
            self.pos = (self.pos + 1) % len(tr)
            return r
        if a == 0xE and self.q6 and not self.q7:
            return 0                    # o sensor de proteção contra gravação: livre
        return 0

    def decode(self, size=35 * 16 * 256):
        """a imagem .dsk a partir dos nibbles; setores ilegíveis ficam zerados (e listados em .bad)"""
        out = bytearray(size)
        self.bad = []
        for t, tr in enumerate(self.tracks):
            n = len(tr)
            seen = set()
            two = bytes(tr) + bytes(tr)
            i = 0
            while i < n:
                j = two.find(b'\xD5\xAA\x96', i)
                if j < 0 or j >= n:
                    break
                f = [((two[j + 3 + 2 * k] << 1) | 1) & two[j + 4 + 2 * k] for k in range(4)]
                vol, trk, sec, chk = f
                i = j + 3
                if vol ^ trk ^ sec ^ chk or trk != t or sec in seen:
                    continue
                k = two.find(b'\xD5\xAA\xAD', j + 11, j + 11 + 40)
                if k < 0:
                    continue
                prev, buf, ok = 0, [], True
                for m in range(343):
                    x = READ_TABLE.get(two[k + 3 + m])
                    if x is None:
                        ok = False
                        break
                    prev ^= x
                    buf.append(prev)
                if not ok or buf[342] != 0:
                    self.bad.append((t, sec))
                    continue
                aux, hi = buf[:86], buf[86:342]
                data = bytes((hi[m] << 2) | ((aux[m % 86] >> (2 * (m // 86))) & 1) << 1 |
                             ((aux[m % 86] >> (2 * (m // 86) + 1)) & 1) for m in range(256))
                off = (t * 16 + P2D[sec]) * 256
                out[off:off + 256] = data
                seen.add(sec)
            for s in range(16):
                if s not in seen and (t, s) not in self.bad:
                    self.bad.append((t, s))
        return bytes(out)


if __name__ == '__main__':      # autoteste: nibbles e volta
    import random
    d = bytes(random.randrange(256) for _ in range(35 * 16 * 256))
    assert Disk2(d).decode() == d
    print('ok')
