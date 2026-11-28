#!/usr/bin/env python3
"""A explosão do Sky Fox como a bola de fogo do River Raid (vermelho e branco).

    mkexplosao.py [VARIANTE (A, a escolhida)]      -> src/explosao.json e build/t2/explosao-prevista.png

No Apple a explosão são 9 figuras (tipos 29-37 da tabela de objetos: t17 $A929-$AC92) desenhadas com
ORA: brancas, com o miolo listrado ($55/$2A) que o chão verde do Apple completa. No TK2000 o chão tem os
pontos na outra posição e o miolo ficava com furos verdes. Aqui cada figura é redesenhada em pares de
pontos do TK2000, como o FIREBALL do riverraid-tk2000 (tools/mksprites.py):
    'W' = os dois pontos do par (branco);  'r' = só o ponto da direita, com o bit 7 (vermelho);  '.' = nada
e src/tkvideo.s (EXPL) desenha byte a byte: 0 não mexe no fundo; com o bit 7 (há vermelho) o byte inteiro
substitui o fundo; só branco: ORA com o fundo, bit 7 apagado. A figura é alinhada numa coluna par (XB),
para os pares da figura caírem nos pares do TK2000.
Mesmo tamanho em bytes que as figuras do Apple: o jogo, o recorte e o apagamento não mudam.
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
# (endereço no Apple, largura em bytes, altura): tipos 29 a 37
FIGS = [(0xA929, 7, 36), (0xAA6D, 5, 28), (0xAB31, 4, 23), (0xABBB, 3, 19), (0xAC1A, 3, 12),
        (0xAC56, 2, 9), (0xAC7A, 1, 5), (0xAC89, 1, 3), (0xAC92, 1, 1)]

VARIANTES = {
    # como a bola de fogo do River Raid: miolo branco grande, anel vermelho com faíscas brancas
    'A': dict(miolo=0.62, anel=0.95, faisca=0.25, fora=0.06),
    # mais vermelho: miolo menor
    'B': dict(miolo=0.42, anel=0.95, faisca=0.18, fora=0.06),
    # a bola branca do Apple, só com o miolo fechado (sem os furos verdes)
    'C': None,
}


def arte(w, h, v, seed):
    """a figura em pares: (linhas de caracteres, distância ao centro de cada par / raio do contorno)"""
    rnd = random.Random(seed)
    npar = (7 * w) // 2
    cx, cy = npar / 2, h / 2
    f1, f2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    rows, dist = [], []
    for y in range(h):
        s, dl = '', []
        for p in range(npar):
            dx = (p + 0.5 - cx) / (npar / 2)
            dy = (y + 0.5 - cy) / (h / 2)
            ang = math.atan2(dy, dx)
            borda = 1 - 0.10 * (1 + math.sin(3 * ang + f1)) / 2 - 0.08 * (1 + math.sin(5 * ang + f2)) / 2
            d = math.hypot(dx, dy) / borda * (1 + 0.10 * (rnd.random() - 0.5))
            dl.append(d)
            if h <= 3:                                   # as menores: um ponto branco com vermelho em volta
                s += 'W' if d < 0.55 else ('r' if d < 1.0 else '.')
            elif d < v['miolo']:
                s += 'W' if rnd.random() > 0.06 else 'r'
            elif d < v['anel']:
                s += 'W' if rnd.random() < v['faisca'] else 'r'
            elif d < 1.3:
                s += 'W' if rnd.random() < v['fora'] else '.'
            else:
                s += '.'
        rows.append(s)
        dist.append(dl)
    return rows, dist


def bytes_de(rows, dist, w):
    """pares -> bytes do TK2000, a figura começando numa coluna par (pares a partir de x = 0). Um byte com
    vermelho substitui o fundo inteiro: os pares vazios dele ficam vermelhos se estão dentro do contorno
    (senão pretos, como fumaça)"""
    out = []
    for line, dl in zip(rows, dist):
        px = [0] * (7 * w + 1)
        red = [0] * w
        for i, c in enumerate(line):
            x = 2 * i
            if c == 'W':
                px[x] = px[x + 1] = 1
            elif c == 'r':
                px[x + 1] = 1
                red[(x + 1) // 7] = 1
        for b in range(w):                               # um byte vermelho com pares vazios fora do contorno
            if red[b] and any(px[x] == 0 and px[x - 1] == 0 and x // 2 < len(dl) and dl[x // 2] >= 1.0
                              for x in range(b * 7 + 1, b * 7 + 7, 2)):
                red[b] = 0                               # ficaria com pretos: o vermelho dele vira branco
                for x in range(b * 7, b * 7 + 7):
                    if px[x] and x % 2 == 1 and x >= 1:
                        px[x - 1] = 1
                    if px[x] and x % 2 == 0:
                        px[x + 1] = 1
        row = []
        for b in range(w):
            v = sum(px[b * 7 + k] << k for k in range(7))
            if red[b]:
                for k in range(7):
                    x = b * 7 + k
                    if x % 2 == 1 and not px[x - 1] and not px[x] and x // 2 < len(dl) and dl[x // 2] < 1.0:
                        v |= 1 << k
                v |= 0x80
            row.append(v)
        out.append(row)
    return out


def branca(a, w, h):
    """a figura do Apple com o miolo fechado: cada par com um ponto aceso vira branco (os dois pontos)"""
    import sfrelocs
    t = sfrelocs._track(17)
    out = []
    for y in range(h):
        px = [0] * (7 * w + 1)
        for j in range(w):
            b = t[a - 0xA000 + y * w + j]
            for k in range(7):
                if b >> k & 1:
                    px[7 * j + k] = 1
        for x in range(0, 7 * w, 2):
            if px[x] or px[x + 1]:
                px[x] = px[x + 1] = 1
        out.append([sum(px[j * 7 + k] << k for k in range(7)) for j in range(w)])
    return out


def tk_img(rows_bytes, fundo):
    """a figura desenhada como o EXPL faz, sobre um fundo do TK2000 (céu ou chão), começando numa coluna par"""
    from PIL import Image
    w = len(rows_bytes[0])
    h = len(rows_bytes)
    W = w + 4
    bg = {'ceu': (0x2A, 0x55), 'chao': (0x55, 0x2A)}[fundo]   # bytes do TK2000 (colunas par, ímpar)
    scr = [[bg[c & 1] for c in range(W)] for _ in range(h + 4)]
    for y, row in enumerate(rows_bytes):
        for j, v in enumerate(row):
            c = 2 + j
            if v == 0:
                continue
            scr[y + 2][c] = v if v & 0x80 else (scr[y + 2][c] | v) & 0x7F
    C = {(0, 1, 0): (20, 200, 40), (0, 0, 1): (40, 80, 255), (1, 1, 0): (20, 207, 253), (1, 0, 1): (255, 60, 40)}
    img = Image.new('RGB', (W * 7, h + 4))
    px = img.load()
    for y, row in enumerate(scr):
        bits, pal = [], []
        for b in row:
            for k in range(7):
                bits.append((b >> k) & 1); pal.append(b >> 7)
        for x in range(0, W * 7 - 1, 2):
            l, r = bits[x], bits[x + 1]
            c = (255, 255, 255) if l and r else (0, 0, 0) if not (l or r) else C[(pal[x], l, r)]
            px[x, y] = px[x + 1, y] = c
    return img


def main():
    var = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'A'
    v = VARIANTES[var]
    out = {}
    figs = []
    for k, (a, w, h) in enumerate(FIGS):
        rb = branca(a, w, h) if v is None else bytes_de(*arte(w, h, v, 1000 + k), w)
        figs.append(rb)
        for y, row in enumerate(rb):
            for j, b in enumerate(row):
                out['%04X' % (a + y * w + j)] = b
    os.makedirs(os.path.join(ROOT, 'build', 'tk'), exist_ok=True)
    json.dump({'variante': var, 'bytes': out}, open(os.path.join(ROOT, 'src', 'explosao.json'), 'w'))
    if '--previa' in sys.argv:
        from PIL import Image
        ims = [tk_img(rb, f) for f in ('ceu', 'chao') for rb in figs[:6]]
        W = sum(i.width + 4 for i in ims[:6])
        s = Image.new('RGB', (W, 2 * 44), (40, 40, 40))
        x = 0
        for i, im in enumerate(ims):
            s.paste(im, (x, (i // 6) * 44))
            x = 0 if i == 5 else x + im.width + 4
        s.resize((s.width * 4, s.height * 4), Image.NEAREST).save(
            os.path.join(ROOT, 'build', 't2', 'explosao-%s.png' % var))
    print('variante', var, len(out), 'bytes')


if __name__ == '__main__':
    main()
