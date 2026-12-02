#!/usr/bin/env python3
"""Lockstep do VisiCalc (etapa 4): o original num Apple II+ de 64K (py65, a partir do estado do AppleWin)
e o porte (build/vctk40.bin: o TK2000 com a tela de 40 colunas) lado a lado, desde a partida a frio
($5A37), com as mesmas teclas.

Os dois começam com a mesma memória: a do estado do AppleWin (o VisiCalc já carregado), com o teste
de memória do Apple trocado pelo topo do TK2000 ($C5F8: as células ficam nos mesmos endereços
lógicos); no porte, os bytes que o porte mudou ($0800-$6FFF), a camada em $C200 e as páginas lógicas
$A0-$C5 da planilha na RAM sob a ROM (+SHEETDELTA).

Em cada ponto de espera por tecla (o laço $0FCE com a fila vazia) confere:
  1. a sequência de PCs dentro do código do VisiCalc (fora do que o porte trocou: o endereço na tela
     L09A7, o teclado L0E0C, L47B4, o teste de memória, a ROM e a camada do TK2000);
  2. a memória: página zero (menos os ponteiros de tela e as variáveis da camada), pilha, $0200-$03FF,
     $0800-$6FFF (menos os bytes trocados), $7000-$76A7 e a planilha inteira por endereço lógico;
  3. a tela: a página de texto do Apple ($0400, 40 x 24) contra o buffer de texto do porte (as linhas por TXTLO/TXTHI;
     40-55 em branco).

    vclockstep.py [-k TECLAS] [-f ARQ] [-v] [-p ADDR=VAL]

TECLAS: texto; \\n = RETURN, \\e = ESC, \\l = ←, \\r = →, \\cX = CTRL+X. -f lê as teclas de um arquivo.
"""
import argparse
import os
import re
import sys
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from a2boot import Apple, Mem
from disk2 import Disk2, boot_rom
from sfboot import load_applewin
from py65.devices.mpu6502 import MPU

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DSK = os.path.join(ROOT, 'reference/ia/VisiCalc_1984_Software_Arts.do')
SNAP = os.path.join(ROOT, 'reference/states/visicalc-ready-18s.yaml')
IMG = os.path.join(ROOT, 'build/vctk40.bin')
LBL = os.path.join(ROOT, 'build/vctk40.lbl')
REF = os.path.join(ROOT, 'build/vcsrc/visicalc.bin')

COLD = 0x5A37
IDLE = 0x0FCE
KEYQ_IN, KEYQ_OUT = 0x68EF, 0x68F0
def _top():
    """o topo lógico da planilha no porte (o TkMemTop: $F8 abaixo do fim da RAM, menos SHEETDELTA)"""
    m = re.search(r'^al ([0-9A-F]+) \.SheetStart$', open(LBL).read(), re.M)
    return ((0xFF - ((int(m.group(1), 16) - 0xA000) >> 8)) << 8) | 0xF8


TOP = _top()

# o que o porte trocou: os PCs aqui dentro não entram na sequência comparada
SKIP = [(0x08B9, 0x08D5), (0x09A7, 0x09C9), (0x0E0C, 0x0E33), (0x1036, 0x1043), (0x47B4, 0x47C7),
        (0x5AF0, 0x5B42)]
# (0x08B9-0x08D5: as trocas de banco, que o L47B4 do Apple chama e o do porte não)


def in_main(pc):
    if pc >= 0x7000 or pc < 0x0200 or 0x0400 <= pc < 0x0800:
        return False
    for a, b in SKIP:
        if a <= pc <= b:
            return False
    return True


MAIN = bytearray(0x10000)
for pc in range(0x10000):
    MAIN[pc] = in_main(pc)


# ---------------------------------------------------------------------------------------------
# o Apple: o Apple do py65 (language card, teclado com latch) com o HOME da ROM (a ROM não existe
# no py65: as chamadas viram RTS; o HOME limpa a tela de texto, e o VisiCalc conta com isso)
class AppleVC(Apple):
    def __init__(self, dsk):
        super().__init__(dsk)
        self.disk = None                              # -D: uma Disk II no slot 1 (tools/disk2.py)

    def read(self, addr):
        if self.disk and 0xC090 <= addr < 0xC0A0:
            return self.disk.access(addr)
        if self.disk and 0xC100 <= addr < 0xC200:   # a ROM da Disk II no slot 1
            return self.rom1[addr - 0xC100]
        return super().read(addr)

    def write(self, addr, v):
        if self.disk and 0xC090 <= addr < 0xC0A0:
            self.disk.access(addr, True, v)
            return
        super().write(addr, v)

    def logical(self, a):
        """o byte no endereço lógico a da planilha (os bancos como o L47B4 do VisiCalc os usa)"""
        if a < 0xC000:
            return self.ram[a]
        if a < 0xD000:
            return self.lc[0][a - 0xC000]
        if a < 0xE000:
            return self.lc[1][a - 0xD000]
        return self.lc_hi[a - 0xE000]


def apple_home(ap):
    for r in range(24):
        base = 0x400 + (r & 7) * 128 + (r >> 3) * 40
        for c in range(40):
            ap.ram[base + c] = 0xA0


def apple_text(ap):
    return [bytes(ap.ram[0x400 + (r & 7) * 128 + (r >> 3) * 40 + c] for c in range(40)) for r in range(24)]


# ---------------------------------------------------------------------------------------------
# o TK2000: 64K de RAM simples (a RAM sob a ROM ligada) e a E/S: o teclado (matriz 8 x 6, como o
# Keyboard.cpp do emulador), o resto ignorado
class TK:
    def __init__(self):
        self.ram = bytearray(0x10000)
        self.kbout = 0
        self.kbctrl = False
        self.matrix = [0] * 8
        self.shift = False
        self.ctrl = False
        self.disk = None                              # -D: a interface de disco (slot 1)

    def read(self, a):
        if self.disk and 0xC090 <= a < 0xC0A0:
            return self.disk.access(a)
        if 0xC000 <= a < 0xC100:
            if a < 0xC020:
                if self.kbout == 1 and self.shift:
                    return 1
                r = 1 if (self.kbctrl and self.ctrl) else 0
                for l in range(8):
                    if self.kbout & (1 << l):
                        r |= self.matrix[l]
                return r
            if a == 0xC05E:
                self.kbctrl = False
            elif a == 0xC05F:
                self.kbctrl = True
            return 0
        return self.ram[a]

    def write(self, a, v):
        if self.disk and 0xC090 <= a < 0xC0A0:
            self.disk.access(a, True, v)
            return
        if 0xC000 <= a < 0xC100:
            if a < 0xC010:
                self.kbout = v
            elif a == 0xC05E:
                self.kbctrl = False
            elif a == 0xC05F:
                self.kbctrl = True
            return
        self.ram[a] = v

    def press(self, k):
        self.matrix = [0] * 8
        self.shift = self.ctrl = False
        if k is None:
            return
        row, col, shift, ctrl = k
        if row is not None:
            self.matrix[row] |= 1 << col
        self.shift, self.ctrl = shift, ctrl


# a matriz do TK2000 (linhas 0-7, colunas 0-5) e o código que o VisiCalc do Apple recebe
ROWS = [[None, 'B', 'V', 'C', 'X', 'Z'], [None, 'G', 'F', 'D', 'S', 'A'], [' ', 'T', 'R', 'E', 'W', 'Q'],
        ['\x08', '5', '4', '3', '2', '1'], ['\x15', '6', '7', '8', '9', '0'], ['\x0a', 'Y', 'U', 'I', 'O', 'P'],
        ['\x0b', 'H', 'J', 'K', 'L', ':'], ['\r', 'N', 'M', ',', '.', '?']]
SHIFTED = {'!': '1', '"': '2', '#': '3', '$': '4', '%': '5', '&': '6', "'": '7', '(': '8', ')': '9', '*': '0',
           ';': ':', '<': ',', '>': '.', '/': '?', '-': 'I', '=': 'O', '+': 'P', '^': 'K', '@': 'L'}
POS = {ch: (r, c) for r, row in enumerate(ROWS) for c, ch in enumerate(row) if ch}


def tk_key(ch):
    """(linha, coluna, shift, ctrl) para um caractere; ESC = CTRL sozinho"""
    if ch == '\x1b':
        return (None, 0, False, True)
    if len(ch) == 2 and ch[0] == '^':
        r, c = POS[ch[1]]
        return (r, c, False, True)
    if ch in POS:
        return POS[ch] + (False, False)
    r, c = POS[SHIFTED[ch]]
    return (r, c, True, False)


# as setas no porte: (vertical?, para trás?)
ARROWS = {'\x08': (False, True), '\x15': (False, False), '\x0b': (True, True), '\x0a': (True, False)}


def apple_code(ch):
    if len(ch) == 2 and ch[0] == '^':
        return (ord(ch[1]) & 0x1F) | 0x80
    return ord(ch) | 0x80


def parse_keys(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == '\\' and s[i + 1:i + 2] == 'c':
            out.append('^' + s[i + 2].upper())
            i += 3
        elif c == '\\' and i + 1 < len(s):
            out.append({'n': '\r', 'e': '\x1b', 'l': '\x08', 'r': '\x15', 'u': '\x0b', 'd': '\x0a',
                        '\\': '\\'}[s[i + 1]])
            i += 2
        else:
            out.append(c.upper())
            i += 1
    return out


# ---------------------------------------------------------------------------------------------
def build(data_disk=None):
    ap = AppleVC(open(DSK, 'rb').read())
    ma = MPU(memory=Mem(ap))
    ap.mpu = ma
    load_applewin(ap, SNAP)
    # o teste de memória do Apple dá o mesmo topo do TK2000 (as células nos mesmos endereços lógicos)
    ap.ram[0x5AF0:0x5B01] = bytes([0xA9, 0xA8, 0x85, 0x9C, 0xA9, 0x76, 0x85, 0x9D,
                                   0xA9, TOP & 0xFF, 0x85, 0x9E, 0xA9, TOP >> 8, 0x85, 0x9F, 0x60])

    img = open(IMG, 'rb').read()
    ref = open(REF, 'rb').read()
    lbl = open(LBL).read()
    sym = {m.group(2): int(m.group(1), 16) for m in re.finditer(r'^al ([0-9A-F]+) \.(\w+)$', lbl, re.M)}
    delta = sym['SheetStart'] - 0xA000
    tk = TK()
    mt = MPU(memory=Mem(tk))
    tk.ram[0:0xA000] = ap.ram[0:0xA000]
    for a in range(0x0800, 0x7000):                   # os bytes que o porte trocou
        if img[a - 0x800] != ref[a - 0x800]:
            tk.ram[a] = img[a - 0x800]
    for L in range(0xA000, TOP + 8):                  # a planilha lógica acima de $A000
        tk.ram[L + delta] = ap.logical(L)
    # a camada: DATA, CODE e TKHIGH, de onde o TkBoot os copia (o operando dos lda # no começo dele)
    tb = 0x7700 - 0x800
    load = (img[tb + 13] << 8 | img[tb + 9]) - 0x800
    mp = open(LBL.replace('.lbl', '.map')).read()
    end = int(re.search(r'^TKHIGH\s+([0-9A-F]+)\s+([0-9A-F]+)', mp, re.M).group(2), 16)
    tk.ram[0xC200:end + 1] = img[load:load + end + 1 - 0xC200]
    if data_disk:                                     # o mesmo disco nos dois, no slot 1 ($05F8 = slot x 16,
        d = open(data_disk, 'rb').read()              # como o TkBoot do porte o põe)
        ap.disk, tk.disk = Disk2(d), Disk2(d)
        ap.rom1 = boot_rom()                          # $C100: no TK2000, a ROM de partida da interface
        tk.ram[0xC100:0xC200] = ap.rom1               # (a camada começa em $C200)
        ap.ram[0x05F8] = tk.ram[0x05F8] = 0x10
    for m in (ma, mt):
        m.pc, m.sp, m.a, m.x, m.y, m.p = COLD, 0xFF, 0, 0, 0, 0x34
    mt.processorCycles = ma.processorCycles
    return ap, ma, tk, mt, delta, sym


class Side:
    def __init__(self, name, mach, mpu, home=None):
        self.name, self.m, self.mpu, self.home = name, mach, mpu, home
        self.pcs = array('H')
        self.n = 0                                    # instruções
        self.snapfn = None                            # a tela (24 linhas de 40) na 1ª leitura do teclado
        self.snap = None                              # depois do ponto de conferência

    def run_to_idle(self, pending=None, max_steps=30_000_000):
        """roda até o laço de espera ($0FCE) com a fila de teclas vazia e, se pending, depois de a
        tecla ter entrado na fila. pending: função chamada a cada entrada em L0E0C (k = contagem);
        devolve True quando a tecla entrou."""
        m, mpu, pcs, main = self.m, self.mpu, self.pcs, MAIN
        ram = m.ram
        entered = pending is None
        k = 0
        for _ in range(max_steps):
            pc = mpu.pc
            if main[pc]:
                pcs.append(pc)
                if pc == IDLE and entered and ram[KEYQ_IN] == ram[KEYQ_OUT]:
                    return True
            elif pc == 0x0E0C:
                if not entered:
                    entered = pending(k)
                    k += 1
            elif self.home and pc == 0xFC58 and not m.lc_read:
                self.home(m)
            mpu.step()
            self.n += 1
        return False


def compare(ap, tk, delta, sym, ma, mt):
    """as diferenças de memória e de tela: lista de textos"""
    out = []
    ign = set(range(0x61, 0x67)) | set(range(0xE8, 0xEF)) | set(range(0xF0, 0xF8)) | {0xFB, 0xFC, 0xFD}
    d = delta >> 8

    def same(a, t):
        """iguais, ou a mesma página lógica da planilha depois do L47B4 de cada um (ponteiros: o Apple
        deixa $A0-$BF e leva $C0-$CF para $D0-$DF; o porte soma SHEETDELTA)"""
        return a == t or (0xA0 <= a < 0xC0 and t == a + d) or (0xD0 <= a <= (TOP >> 8) + 0x10 and t == a - 0x10 + d)
    for z in range(256):
        a, t = ap.ram[z], tk.ram[z]
        if z not in ign and not same(a, t):
            out.append('zp $%02X: Apple %02X, TK %02X' % (z, a, t))
    if ma.sp != mt.sp:
        out.append('SP: Apple %02X, TK %02X' % (ma.sp, mt.sp))
    for a in range(0x100 + ma.sp + 1, 0x200):
        if ap.ram[a] != tk.ram[a]:
            out.append('pilha $%04X: Apple %02X, TK %02X' % (a, ap.ram[a], tk.ram[a]))
    img = open(IMG, 'rb').read()
    ref = open(REF, 'rb').read()
    ignore = {0x65C1, 0x65B5}                         # o temporário do L09A7 do Apple, o banco do language card
    # a entrada de teclas (fila, a última tecla e as marcas dela, o temporário do L63B9): com as setas do
    # porte, o Apple recebe duas teclas (espaço e ←/→) para uma, e esses bytes deixam de bater
    ignore |= set(range(0x68C9, 0x68F1)) | {0x769B}
    # o X guardado pelo L1AB5 (comandos de disco): no Apple, o resto do LDX L65B5 da troca de banco
    # ($08C3), que o porte não roda; o L1AB5 só o guarda e devolve (as sequências de PCs são iguais)
    # (e o X que o L137F guarda depois de um comando de disco: o mesmo resto, usado só num erro,
    # quando o comando o põe)
    ignore |= {0x7544, 0x753F}
    ignore |= {0x03F2, 0x03F3, 0x03F4}                # o vetor do RESET: no porte, RStub em $0520 (src/tk.s)
    for a in list(range(0x0200, 0x0400)) + list(range(0x0800, 0x76A8)):
        if 0x0800 <= a < 0x7000 and img[a - 0x800] != ref[a - 0x800]:
            continue
        if a in ignore or a in (0x2B8B, 0x2B8C):
            continue
        if a in (0x6F29, 0x68FE):                     # marcas: só o bit 7 conta (BIT, ROR, LSR)
            if (ap.ram[a] ^ tk.ram[a]) & 0x80:
                out.append('$%04X: Apple %02X, TK %02X' % (a, ap.ram[a], tk.ram[a]))
            continue
        if not (same(ap.ram[a], tk.ram[a]) if a >= 0x7000 else ap.ram[a] == tk.ram[a]):
            out.append('$%04X: Apple %02X, TK %02X' % (a, ap.ram[a], tk.ram[a]))
    for L in range(0x76A8, TOP + 8):
        t = tk.ram[L] if L < 0xA000 else tk.ram[L + delta]
        if ap.logical(L) != t:
            out.append('planilha $%04X: Apple %02X, TK %02X' % (L, ap.logical(L), t))
    at = apple_text(ap)
    for r in range(24):
        row = tkrow(tk, sym, r)
        if row != at[r]:
            out.append('tela linha %d:\n   Apple %s\n   TK    %s' % (r, show(at[r]), show(row)))
    return out


def tkrow(tk, sym, r):
    """a linha r da tela do porte (40 colunas): o endereço pela tabela TXTLO/TXTHI, que SetWidth monta"""
    a = tk.ram[sym['TXTLO'] + r] | tk.ram[sym['TXTHI'] + r] << 8
    return bytes(tk.ram[a:a + 40])


def show(b):
    s = ''
    for c in b:
        ch = chr((c & 0x3F) ^ 0x20 | 0x20) if (c & 0x3F) >= 0x20 else chr((c & 0x3F) | 0x40)
        s += ch.lower() if c < 0x80 and ch.isalpha() else ch
    return s


def pcdiff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return None if len(a) == len(b) else n


def main():
    p = argparse.ArgumentParser()
    p.add_argument('-k', default='')
    p.add_argument('-f')
    p.add_argument('-v', action='store_true')
    p.add_argument('-s', action='append', default=[], type=int, help='N: mostra a tela do porte depois da tecla N')
    p.add_argument('-d', help='ARQ: grava a planilha lógica do Apple no fim ($76A8 até o topo), para comparar '
                   'com um despejo do emulador (tools/sheetcmp.py)')
    p.add_argument('-c', help='ARQ: grava os PCs do VisiCalc que rodaram (cobertura)')
    p.add_argument('-p', action='append', default=[], help='ADDR=VAL: muda um byte só no porte, depois da '
                   'partida (para conferir que o lockstep acha uma diferença)')
    p.add_argument('-w', type=int, default=0, help='N: antes de cada tecla, N leituras do teclado sem '
                   'tecla (o que o VisiCalc faz enquanto espera: o eco da linha de edição)')
    p.add_argument('-D', help='DSK: um disco no slot 1 dos dois lados; no fim, as imagens gravadas '
                   'pelos dois são comparadas')
    p.add_argument('-o', help='PREFIXO: grava PREFIXO-apple.dsk e PREFIXO-tk.dsk no fim (com -D)')
    args = p.parse_args()
    text = args.k if not args.f else open(args.f).read().replace('\n', '')
    keys = parse_keys(text)
    ap, ma, tk, mt, delta, sym = build(args.D)
    A = Side('Apple', ap, ma, home=apple_home)
    T = Side('TK', tk, mt)
    # a tela também é comparada na leitura do teclado em que a tecla entra: com -w N (N leituras
    # sem tecla antes de cada uma), o que o VisiCalc desenha enquanto espera (o eco da linha de
    # edição) entra na comparação
    A.snapfn = lambda: apple_text(ap)
    T.snapfn = lambda: [tkrow(tk, sym, r) for r in range(24)]
    total_diff = 0

    def check(label, pcs=True):
        nonlocal total_diff
        d = pcdiff(A.pcs, T.pcs) if pcs else None
        if d is not None:
            print('%s: PCs diferentes na posição %d de %d/%d' % (label, d, len(A.pcs), len(T.pcs)))
            print('   Apple', ' '.join('%04X' % x for x in A.pcs[max(0, d - 8):d + 8]))
            print('   TK   ', ' '.join('%04X' % x for x in T.pcs[max(0, d - 8):d + 8]))
            total_diff += 1
            return False
        diffs = compare(ap, tk, delta, sym, ma, mt)
        if A.snap is not None and T.snap is not None:
            for r in range(24):
                if A.snap[r] != T.snap[r]:
                    diffs.append('tela (na leitura do teclado) linha %d:\n   Apple %s\n   TK    %s' % (
                        r, show(A.snap[r]), show(T.snap[r])))
        A.snap = T.snap = None
        if diffs:
            total_diff += 1
            print('%s: %d diferenças' % (label, len(diffs)))
            for x in diffs[:25]:
                print('  ', x)
        elif args.v:
            print('%s: igual (%d PCs)' % (label, len(A.pcs)))
        return not diffs

    for s in (A, T):
        if not s.run_to_idle():
            sys.exit('%s não chegou à espera por tecla' % s.name)
    ok = check('partida')
    for pv in args.p:
        a, v = (int(x, 16) for x in pv.split('='))
        tk.ram[a] = v
    npcs = len(A.pcs)
    cover = set(A.pcs)
    A.pcs = array('H'); T.pcs = array('H')
    for i, ch in enumerate(keys):
        # o porte primeiro: a tecla fica apertada até entrar na fila (ESC: o CTRL sozinho, solto depois
        # de duas leituras); conta em que chamada do L0E0C ela entrou, para o Apple recebê-la na mesma
        k = tk_key(ch)
        got = {}

        def pend_tk(n, k=k):
            q = tk.ram[KEYQ_IN]
            if 'q' not in got:
                if n < args.w:                        # -w: o usuário demora; o VisiCalc espera
                    return False
                got['q'] = q
                T.snap = T.snapfn()
                tk.press(k)
                return False
            if q != got['q']:
                tk.press(None)
                got['n'] = n - 1                     # entrou durante a chamada anterior
                return True
            if k[0] is None and n >= 2:
                tk.press(None)                        # ESC: solta o CTRL
            return False
        if not T.run_to_idle(pend_tk):
            sys.exit('TK: a tecla %r não foi processada' % ch)
        when = got.get('n', 0)
        # as setas do porte (TkArrow): no Apple, o espaço antes (se a direção tem de mudar) e ← ou →;
        # aí só a memória e a tela são comparadas (os caminhos são outros)
        seq = [ch]
        if ch in ARROWS:
            want_v, back = ARROWS[ch]
            seq = ([' '] if bool(ap.ram[0x93] & 0x80) != want_v else []) + ['\x08' if back else '\x15']
            if len(seq) == 2 and ap.ram[0x6E2D]:      # no meio de uma entrada o espaço é um caractere:
                seq = ['\r'] + seq                   # termina a entrada antes (o que o porte faz)
        for j, c in enumerate(seq):
            def pend_ap(n, ch=c, when=(when if j == 0 else 0), first=(j == 0)):
                if n == when:
                    if first:
                        A.snap = A.snapfn()
                    ap.key = apple_code(ch)
                return n >= when and not (ap.key & 0x80)
            if not A.run_to_idle(pend_ap):
                sys.exit('Apple: a tecla %r não foi processada' % c)
        label = 'tecla %d %r' % (i + 1, ch)
        ok = check(label, pcs=ch not in ARROWS) and ok
        npcs += len(A.pcs)
        cover.update(A.pcs)
        if i + 1 in args.s:
            print('-- tela depois da tecla %d %r' % (i + 1, ch))
            for r in range(24):
                print('   ' + show(tkrow(tk, sym, r)))
        A.pcs = array('H'); T.pcs = array('H')
    if args.d:
        hdr = bytes([ap.ram[0x6E20], ap.ram[0x6E21], ap.ram[0x766F], ap.ram[0x7670]])   # fim do índice, começo das células
        open(args.d, 'wb').write(hdr + bytes(ap.logical(L) for L in range(0x76A8, TOP + 8)))
    if args.D:
        da, dt = ap.disk.decode(), tk.disk.decode()
        orig = open(args.D, 'rb').read()
        ns = sum(da[i:i + 256] != orig[i:i + 256] for i in range(0, len(da), 256))
        print('disco: %d setores mudaram; %d nibbles gravados no Apple, %d no TK; setores ilegíveis %d/%d; '
              'as imagens dos dois lados: %s' % (ns, ap.disk.written, tk.disk.written, len(ap.disk.bad),
                                                 len(tk.disk.bad), 'IGUAIS' if da == dt else 'DIFERENTES'))
        if da != dt:
            total_diff += 1
        if args.o:
            open(args.o + '-apple.dsk', 'wb').write(da)
            open(args.o + '-tk.dsk', 'wb').write(dt)
    if args.c:
        open(args.c, 'w').write(''.join('%04X\n' % pc for pc in sorted(cover)))
    print('%d teclas, %d PCs do VisiCalc comparados, instruções: Apple %d, TK %d; %s' % (
        len(keys), npcs, A.n, T.n, 'IGUAIS' if not total_diff else '%d pontos com diferença' % total_diff))
    for r in range(24):
        print('   ' + show(tkrow(tk, sym, r)))


if __name__ == '__main__':
    main()
