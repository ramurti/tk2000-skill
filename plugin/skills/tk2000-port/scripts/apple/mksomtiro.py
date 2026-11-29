#!/usr/bin/env python3
"""Prévias dos sons do tiro e da explosão do Sky Fox no TK2000 (para o dono do projeto escolher).

    mksomtiro.py        -> build/spk/explosao-*.wav e build/spk/tiro-*.wav

No Apple sem placa, o tiro do jogador ($8770: $1B = 13) e a explosão (o som A, $6967) são rajadas de
cliques, um por tique do motor de som; no porte cada rajada virou um estalinho só, e quase não se
ouve. O alto-falante do TK2000 só toca com o processador tocando, e os tiques chegam em rajadas (de
0,1 ms a 20 ms entre um e outro): como no riverraid-tk2000 (src/sound.s, PlayBurst), cada som é uma
rajada contínua e curta na hora do evento, e o jogo para esse tempo.

A base é a gravação do jogo de verdade no emulador do TK2000 (Tank Training 1, tiros e quatro tanques
abatidos): build/som2/som.wav e build/som2/log.txt (run-regs -L 6A19,6A24,6967,8770: ciclo, PC, volta).
O tiro: $8770 (chamado de $2C7B); o abate: $6967 chamado de $987A (os projéteis dos tanques que
explodem no chão também tocam o som A, chamado de $7F86: esses continuam como estão).
Cada som é inserido no ponto do evento, com o resto do som parado pelo mesmo tempo.
"""
import array, os, wave

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SPK = os.path.join(ROOT, 'build', 'spk')
C = 1022727                     # ciclos por segundo do TK2000
R = 44100
ITER = 39                       # ciclos de uma volta do laço da rajada (PlayBurst do River Raid)
OFS = 6.9                       # segundos do ciclo 0 até o Play (o boot e o CALL)
T0, T1 = 67.0, 82.0             # o trecho (segundos do Play)
AMP = 20000


def rajada(ms, p0, p1, tom=False):
    """os níveis do alto-falante (44,1 kHz) de uma rajada: ruído (LFSR de 8 bits, como no River Raid) ou
    tom, com o período (voltas do laço) indo de p0 a p1"""
    n = int(ms / 1000 * C / ITER)          # voltas do laço
    out, lfsr, spk, cnt, lvl = [], 1, 0, 1, 1
    acc = 0.0
    per = p0
    for k in range(n):
        per = p0 + (p1 - p0) * k / max(1, n - 1)
        cnt -= 1
        if cnt <= 0:
            cnt = max(1, int(per))
            if tom:
                lvl = -lvl
            else:
                lfsr = (lfsr >> 1) ^ (0xB8 if lfsr & 1 else 0)
                if (lfsr & 1) != spk:
                    spk = lfsr & 1
                    lvl = -lvl
        acc += ITER / C * R
        while acc >= 1:
            out.append(lvl * AMP)
            acc -= 1
    return out


def base():
    w = wave.open(os.path.join(ROOT, 'build', 'som2', 'som.wav'))
    n = w.getnframes()
    a = array.array('h', w.readframes(n))
    r = n / 100.0                          # amostras por segundo emulado (o emulador dá um pouco mais)
    seg = a[int(T0 * r):int(T1 * r)]
    # para 44,1 kHz
    out = [seg[int(i * r / R)] for i in range(int((T1 - T0) * R))]
    return out


def eventos():
    tiros, abates = [], []
    for l in open(os.path.join(ROOT, 'build', 'som2', 'log.txt')):
        c, pc, ret = l.split()
        t = int(c) / C - OFS
        if T0 <= t < T1:
            if pc == '8770':
                tiros.append(t)
            elif pc == '6967' and ret == '987A':
                abates.append(t)
    return tiros, abates


def monta(b, ins):
    """b com os sons inseridos (lista de (t, níveis)): o resto espera o som acabar"""
    out, pos = [], 0
    for t, s in sorted(ins):
        i = int((t - T0) * R)
        out.extend(b[pos:i])
        last = out[-1] if out else 0
        out.extend(s)
        out.append(last)
        pos = i
    out.extend(b[pos:])
    return out


def grava(nome, x):
    w = wave.open(os.path.join(SPK, nome), 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
    w.writeframes(array.array('h', [max(-32767, min(32767, int(v))) for v in x]).tobytes())
    w.close()
    print(nome, '%.1f s' % (len(x) / R))


def recorta(arq, a, b, nome):
    w = wave.open(arq)
    r, ch = w.getframerate(), w.getnchannels()
    w.setpos(int(a * r))
    x = array.array('h', w.readframes(int((b - a) * r)))[::ch]
    grava(nome, x)


EXPL = {    # (ms, período inicial, período final): ruído que escurece
    'A': (80, 3, 20),           # a explosão de inimigo do River Raid
    'B': (200, 3, 40),          # mais longa
    'C': (350, 4, 40),          # como a queda do avião do River Raid
}
TIRO = {
    'A': (30, 35, 70, True),    # o míssil do River Raid: tom de 374 a 187 Hz
    'B': (25, 7, 22, True),     # "piu" de laser: tom de ~1.870 a ~600 Hz
    'C': (15, 2, 6, False),     # "tec": ruído claro
}


def main():
    os.makedirs(SPK, exist_ok=True)
    b = base()
    tiros, abates = eventos()
    print('no trecho: %d tiros, %d abates' % (len(tiros), len(abates)))
    recorta(os.path.join(SPK, 'demo.wav'), 55, 69, 'som-0-apple-sem-placa.wav')
    recorta(os.path.join(SPK, '3-voo-mockingboard.wav'), 0, 20, 'som-0-apple-com-placa.wav')
    grava('som-1-tk2000-hoje.wav', b)
    for k, (ms, p0, p1) in EXPL.items():
        grava('explosao-%s.wav' % k, monta(b, [(t, rajada(ms, p0, p1)) for t in abates]))
    for k, (ms, p0, p1, tom) in TIRO.items():
        grava('tiro-%s.wav' % k, monta(b, [(t, rajada(ms, p0, p1, tom)) for t in tiros]))


if __name__ == '__main__':
    main()
