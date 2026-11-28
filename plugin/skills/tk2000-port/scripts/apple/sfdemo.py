#!/usr/bin/env python3
"""Teste 2: a demonstração no AppleWin contra a do emulador do TK2000, tela por tela.

    sfdemo.py SNAPDIR FLIPS.bin [TKOUT]

SNAPDIR: estados salvos do AppleWin (awrun.py --snap T, repetido; um a cada segundo). Cada estado é
tirado num ciclo exato (ler a memória com o emulador rodando, como o awrun --mem, mistura quadros).
FLIPS.bin: build/run-regs -F DE:ARQ, cada troca da página mostrada no TK2000 (ciclo, página, os 8K da
página nova, completa). TKOUT (opcional): a saída do run-regs com capturas frequentes (-s) e
-m 2000:8192 -m A000:8192, para as telas que o jogo desenha direto na página mostrada.

A página que o Apple mostra vira o que o TK2000 deve mostrar (sfcores.Screens.expect, a mesma regra
de cores do porte) e procura-se, entre os quadros do TK2000, o de menos bytes diferentes. A
demonstração é determinística: com a página completa, tem de haver um quadro idêntico. Não precisa
casar relógio nem tempo de parede (as cargas de disco têm velocidades diferentes nos dois emuladores),
mas a ordem dos quadros casados tem de crescer. Folhas das telas que diferem: build/t2/folha-T.png.
"""
import glob, os, re, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import sfcores

ROOT = sfcores.ROOT
VIS = [o for o in range(0x2000) if (o & 0x7F) < 0x78]
CLOCK = 1022727


def snap(path):
    lines = open(path).read().split('\n')
    i = next(k for k, ln in enumerate(lines) if ln.strip() == 'Main Memory:')
    out = bytearray()
    for ln in lines[i + 1:]:
        t = ln.strip()
        if len(t) < 6 or t[4] != ':':
            break
        out += bytes.fromhex(t[6:])
    vm = int(next(ln for ln in lines if 'Video Mode:' in ln).split(':')[1], 16)
    return out + bytes(0x10000 - len(out)), bool(vm & 0x20), bool(vm & 0x40)


def frames(flips, tkout):
    out = []
    d = open(flips, 'rb').read()
    for k in range(0, len(d) - 8200, 8201):
        c, pg = struct.unpack_from('<QB', d, k)
        out.append(('troca', c / CLOCK, pg, d[k + 9:k + 9 + 0x2000]))
    if tkout:
        t = pag = None; pages = {}
        for ln in open(tkout):
            m = re.match(r't=([\d.]+) captura', ln)
            if m:
                t = float(m.group(1)); pages = {}; continue
            m = re.search(r'pag (\d)', ln)
            if m:
                pag = int(m.group(1)); continue
            m = re.match(r'\s+\[(2000|A000)\] (.*)', ln)
            if m and t is not None:
                pages[m.group(1)] = bytes.fromhex(m.group(2))
                if len(pages) == 2:
                    out.append(('captura', t, pag, pages['2000' if pag == 1 else 'A000'])); t = None
    return out


def main():
    a = sys.argv[1:]
    snaps = sorted(glob.glob(os.path.join(a[0], 'snap-*.yaml')),
                   key=lambda p: float(re.search(r'snap-([\d.]+)', p).group(1)))
    F = frames(a[1], a[2] if len(a) > 2 else None)
    print('%d quadros do TK2000' % len(F))
    sc = None; ruins = 0; last = -1
    for p in snaps:
        t = float(re.search(r'snap-([\d.]+)', p).group(1))
        ram, pg2, text = snap(p)
        if sc is None:
            sc = sfcores.Screens(ram)
        sc.ram = ram; sc.update()
        base = 0x4000 if pg2 else 0x2000
        exp = bytes(sc.expect(base + o, ram[base + o]) for o in range(0x2000))
        best = None
        for k, (kind, tt, pag, pgb) in enumerate(F):
            d = sum(1 for o in VIS if exp[o] != pgb[o])
            if best is None or d < best[0]:
                best = (d, k)
            if d == 0:
                break
        d, k = best
        kind, tt, pag, pgb = F[k]
        ok = d == 0
        ruins += not ok
        print('Apple %5.0fs pág %d %-8s | TK %6.2fs pág %d (%s) | %s%s' % (
            t, 2 if pg2 else 1, sc.kind[base] or '-', tt, pag, kind,
            'idêntica' if ok else '%d bytes diferentes' % d,
            '' if tt >= last or not ok else '  (fora de ordem!)'), flush=True)
        if ok:
            last = tt
        else:
            from sflockstep import tk_render
            from PIL import Image
            def img(page):
                r = bytearray(0x10000); r[0x2000:0x4000] = page
                return tk_render(r, False)
            A, B = img(exp), img(pgb)
            s = Image.new('RGB', (A.width * 2 + 8, A.height))
            s.paste(A, (0, 0)); s.paste(B, (A.width + 8, 0))
            s.save(os.path.join(ROOT, 'build', 't2', 'folha-%03.0f.png' % t))
    print('telas: %d; com diferença: %d' % (len(snaps), ruins))


if __name__ == '__main__':
    main()
