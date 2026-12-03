#!/usr/bin/env python3
"""Roteiro do filme de demonstração: uma sessão do VisiCalc no TK2000 digitada no ritmo de uma
pessoa, sem cortes. Gera os eventos do harness (build/run -n), roda o emulador gravando os quadros
(-V) e o som (-a), e escreve build/filme/teclas.json (as teclas do TK2000 apertadas, para o
desenho do teclado).

    roteiro.py [--so-capturas]     (--so-capturas: sem vídeo, só as capturas de conferência)
"""
import json, os, random, subprocess, sys, shutil

OUT = 'build/filme'
rnd = random.Random(1985)

# caractere -> (nome da tecla no harness, teclas do TK2000 que a pessoa aperta)
SHIFTED = {'/': '?', '>': '>', '<': '<', ';': ':', '+': 'P', '-': 'I', '=': 'O', '^': 'K', '@': 'L',
           '!': '1', '"': '2', '#': '3', '$': '4', '%': '5', '&': '6', "'": '7', '(': '8', ')': '9',
           '*': '0'}
PLAIN = {'.': '>', ',': '<', ':': ':', '?': '?'}


def keys_for(c):
    if c == '\n':
        return 'return', ['return']
    if c == ' ':
        return 'space', ['space']
    if c.isalpha():
        return c.lower(), [c.upper()]
    if c.isdigit():
        return c, [c]
    if c in PLAIN:
        return c, [PLAIN[c]]
    if c in SHIFTED:
        return c, ['shift', SHIFTED[c]]
    raise ValueError(c)


class Script:
    def __init__(self):
        self.t = 1.0
        self.args = []
        self.vis = []           # (tecla, aperta, solta)
        self.shots = []
        self.marks = []

    def j(self, base, spread=0.25):
        return max(0.05, rnd.gauss(base, base * spread))

    def press(self, name, vis, hold=None):
        hold = hold or self.j(0.10, 0.2)
        shift = 'shift' in vis
        if shift:               # SHIFT antes, solto depois (como uma pessoa)
            self.vis.append(('shift', self.t, self.t + hold + 0.16))
            self.t += 0.08
        self.args += ['-k', '%.3f:%.3f:%s' % (self.t, hold, name)]
        for v in vis:
            if v != 'shift':
                self.vis.append((v, self.t, self.t + hold))
        self.t += hold + (0.08 if shift else 0)

    def type(self, text, speed=0.19):
        prev = ''
        for c in text:
            name, vis = keys_for(c)
            gap = self.j(speed)
            if prev == ' ' or (c.isdigit() != prev.isdigit()):
                gap += self.j(0.06)
            if 'shift' in vis:
                gap += self.j(0.10)
            self.t += gap
            self.press(name, vis)
            if c == '\n':
                self.t += self.j(0.55)
            prev = c

    def tap(self, name, n=1, gap=0.26):
        for _ in range(n):
            self.t += self.j(gap, 0.2)
            self.press(name, [name])

    def hold(self, name, secs):
        self.t += self.j(0.3)
        self.args += ['-k', '%.3f:%.3f:%s' % (self.t, secs, name)]
        self.vis.append((name, self.t, self.t + secs))
        self.t += secs

    def esc(self):
        self.t += self.j(0.3)
        self.press('ctrl', ['ctrl'], hold=self.j(0.14))

    def wait(self, s):
        self.t += s

    def shot(self, name):
        self.t += 0.4
        self.shots.append((name, self.t))
        self.args += ['-s', '%.3f:%s/%s.ppm' % (self.t, OUT, name)]

    def mark(self, label):
        self.marks.append((round(self.t, 2), label))


def roteiro():
    s = Script()
    # BASIC do TK2000 -> partida do VisiCalc pelo disco
    s.wait(1.5)
    s.type('CALL 49408\n', 0.21)
    s.mark('partida')
    s.wait(7.5)                                   # o VisiCalc carrega (~5 s) e mostra a abertura
    s.esc()                                       # sai da abertura
    s.wait(1.2)
    s.shot('c01-vazia')

    s.mark('rotulos')
    s.type('VENDAS'); s.tap('right'); s.type('"1985\n')
    s.wait(0.6)
    s.type('>A3\n'); s.type('TAXA'); s.tap('right'); s.type('1.05\n')
    s.type('>A5\n'); s.type('MES'); s.tap('down'); s.type('VENDAS'); s.tap('down')
    s.type('CUSTO'); s.tap('down'); s.type('LUCRO\n')
    s.shot('c02-rotulos')

    s.mark('meses')
    s.type('>B5\n'); s.type('1'); s.tap('right'); s.type('+B5+1\n')
    s.wait(0.5)
    s.type('/R'); s.wait(0.5); s.type('\n'); s.wait(0.4); s.type('D5.M5\n'); s.wait(0.6); s.type('R')
    s.wait(1.5)
    s.shot('c03-meses')

    s.mark('vendas')
    s.type('>B6\n'); s.type('1000'); s.tap('right'); s.type('+B6*B3\n')
    s.wait(0.5)
    s.type('/R'); s.wait(0.5); s.type('\n'); s.wait(0.4); s.type('D6.M6\n')
    s.wait(0.7); s.type('R'); s.wait(0.7); s.type('N')
    s.wait(1.5)
    s.shot('c04-vendas')

    s.mark('custo-lucro')
    s.type('>B7\n'); s.type('+B6*.6\n')
    s.type('/R'); s.wait(0.5); s.type('\n'); s.wait(0.4); s.type('C7.M7\n'); s.wait(0.7); s.type('R')
    s.wait(1.5)
    s.tap('down'); s.type('+B6-B7\n')
    s.type('/R'); s.wait(0.5); s.type('\n'); s.wait(0.4); s.type('C8.M8\n')
    s.wait(0.7); s.type('R'); s.wait(0.7); s.type('R')
    s.wait(1.5)
    s.type('/GFI'); s.wait(2.0)
    s.type('>B3\n'); s.wait(0.6); s.type('/F$'); s.wait(1.5)
    s.shot('c05-tabela')

    s.mark('totais')
    s.type('>N5\n'); s.wait(1.0); s.type('TOTAL'); s.tap('down'); s.type('@SUM(B6.M6)\n')
    s.type('/R'); s.wait(0.5); s.type('\n'); s.wait(0.4); s.type('N7.N8\n')
    s.wait(0.7); s.type('R'); s.wait(0.7); s.type('R')
    s.wait(1.5)
    s.shot('c06-totais')

    s.mark('resumo')
    s.type('>A22\n'); s.wait(1.0)
    s.type('MEDIA'); s.tap('right'); s.type('@AVERAGE(B8.M8)\n')
    s.tap('down'); s.tap('left'); s.type('MAIOR'); s.tap('right'); s.type('@MAX(B8.M8)\n')
    s.tap('down'); s.tap('left'); s.type('MENOR'); s.tap('right'); s.type('@MIN(B8.M8)\n')
    s.wait(1.0)
    s.shot('c07-resumo')

    s.mark('rolar')                               # passeio: as setas seguradas rolam a tela
    s.type('>A1\n'); s.wait(1.5)
    s.hold('right', 5.0); s.wait(0.6); s.tap('right'); s.wait(1.2)
    s.hold('down', 4.6); s.wait(0.6); s.tap('down'); s.wait(1.2)
    s.shot('c08-canto')
    s.hold('left', 6.2); s.wait(1.5)
    s.hold('up', 5.4); s.wait(1.2)
    s.shot('c09-volta')

    s.mark('mudar-taxa')                          # mudar um valor: tudo se recalcula
    s.type('>B3\n'); s.wait(0.8); s.type('1.1\n'); s.wait(2.0)
    s.shot('c10-taxa')
    s.type('>N8\n'); s.wait(2.5)
    s.type('>B24\n'); s.wait(2.5)
    s.mark('mudar-vendas')
    s.type('>B6\n'); s.wait(0.8); s.type('1500\n'); s.wait(2.0)
    s.shot('c11-vendas')
    s.type('>N8\n'); s.wait(2.5)
    s.type('>B24\n'); s.wait(2.5)
    s.type('>A1\n'); s.wait(1.5)

    s.mark('gravar')
    s.type('/S'); s.wait(0.8); s.type('S'); s.wait(0.6); s.type('VENDAS85\n')
    s.wait(7.0)
    s.shot('c12-gravado')
    s.mark('limpar')
    s.type('/C'); s.wait(0.9); s.type('Y'); s.wait(2.5)
    s.shot('c13-limpo')
    s.mark('carregar')
    s.type('/S'); s.wait(0.8); s.type('L'); s.wait(0.8); s.type('VENDAS85\n')
    s.wait(11.5)
    s.shot('c14-carregado')
    s.type('>N8\n'); s.wait(2.5)
    s.type('>A1\n'); s.wait(3.0)
    s.shot('c15-fim')
    s.mark('fim')
    return s


def main():
    only_shots = '--so-capturas' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    s = roteiro()
    disk = OUT + '/disco.dsk'
    shutil.copy('dist/visicalc.dsk', disk)
    total = s.t + 0.5
    a = ['./build/run', disk, '-n'] + s.args + ['-t', '%.2f' % total]
    if not only_shots:
        a += ['-V', OUT + '/video.rgb', '-a', '0:%.2f:%s/som.wav' % (total, OUT)]
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
    json.dump({'total': total, 'keys': s.vis, 'marks': s.marks}, open(OUT + '/teclas.json', 'w'))
    print('duração %.1f s (%d:%02d), %d teclas' % (total, total // 60, total % 60, len(s.vis)))
    for m in s.marks:
        print('  %6.1f  %s' % m)
    sys.path.insert(0, 'tools'); import scrtext
    for name, t in s.shots:
        print('== %s (%.1f s)' % (name, t))
        print('\n'.join(l for l in scrtext.text('%s/%s.ppm' % (OUT, name)) if l.strip()))


if __name__ == '__main__':
    main()
