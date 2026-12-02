#!/usr/bin/env python3
"""Um markdown simples num .docx (A4, Arial), para abrir no Word ou no Google Docs (Arquivo > Abrir >
Fazer upload: ele converte). Adaptado do mkinstrucoes.py da skill (Sky Fox).

    mkdocx.py [--cartao] ENTRADA.md SAIDA.docx

--cartao: um cartão de referência: letra menor, margens estreitas, as seções sem página nova.

O markdown: # título do documento; ## capítulo (Título 1, numa página nova); ### e #### seções;
parágrafos, listas (- e 1., com linhas de continuação recuadas), tabelas, imagens (várias na mesma
linha saem lado a lado, caminhos relativos ao .md), blocos de código (```), separadores (---),
**negrito**, *itálico* e `código`. Precisa do python-docx.
"""
import os, re, sys
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

LARG = 6.3                                   # polegadas úteis (A4 com margens de 1")
IMG = re.compile(r'!\[([^\]]*)\]\(([^)]+)\)')


# --- o .docx ---------------------------------------------------------------------------------------------
INLINE = re.compile(r'(\*\*[^*]+?\*\*|\*[^*]+\*|`[^`]+`)')


def runs(par, texto, negrito=False):
    for pedaço in INLINE.split(texto):
        if not pedaço:
            continue
        if pedaço.startswith('**'):
            r = par.add_run(pedaço[2:-2].replace('`', '')); r.bold = True
        elif pedaço.startswith('`'):
            r = par.add_run(pedaço[1:-1]); r.font.name = 'Courier New'
        elif pedaço.startswith('*') and len(pedaço) > 2:
            r = par.add_run(pedaço[1:-1]); r.italic = True
        else:
            r = par.add_run(pedaço)
        if negrito:
            r.bold = True


def sombra(cell, cor):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), cor)
    tcpr.append(shd)


def linha_embaixo(par):
    ppr = par._p.get_or_add_pPr()
    b = OxmlElement('w:pBdr')
    e = OxmlElement('w:bottom')
    e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), '6'); e.set(qn('w:space'), '1'); e.set(qn('w:color'), '999999')
    b.append(e); ppr.append(b)


def tabela(doc, linhas, cartao=False):
    cel = [[c.strip() for c in l.strip().strip('|').split('|')] for l in linhas]
    cel = [r for r in cel if not all(re.fullmatch(r':?-{3,}:?', c) for c in r)]
    n = max(len(r) for r in cel)
    tam = [max(len(re.sub(r'[*`]', '', r[i])) if i < len(r) else 0 for r in cel) for i in range(n)]
    tam = [max(8, min(t, 60)) for t in tam]
    larg = [LARG * t / sum(tam) for t in tam]
    t = doc.add_table(rows=len(cel), cols=n)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, r in enumerate(cel):
        for j in range(n):
            c = t.cell(i, j)
            c.width = Inches(larg[j])
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0 if cartao else 2)
            runs(p, r[j] if j < len(r) else '', negrito=(i == 0))
            if i == 0:
                sombra(c, 'D9E2F3')
    if not cartao:
        doc.add_paragraph()


def numerado(doc, num, texto):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(3)
    runs(p, '%s\t%s' % (num, texto))
    p.paragraph_format.tab_stops.add_tab_stop(Inches(0.35))



def sombra_par(p, cor):
    ppr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), cor)
    ppr.append(shd)


def docx(txt, saida, base, cartao=False):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)      # A4
    for m in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, m, Inches(0.6 if cartao else 1))
    st = doc.styles['Normal']
    st.font.name = 'Arial'; st.font.size = Pt(8.5 if cartao else 10.5)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Arial')
    st.paragraph_format.space_after = Pt(6)
    tams = (('Title', 15), ('Heading 1', 11), ('Heading 2', 10), ('Heading 3', 9)) if cartao else \
        (('Title', 24), ('Heading 1', 18), ('Heading 2', 13), ('Heading 3', 11))
    for nome, tam in tams:
        h = doc.styles[nome]
        h.font.name = 'Arial'; h.font.size = Pt(tam); h.font.bold = True
        h.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        h.paragraph_format.space_before = Pt(5 if cartao else 12); h.paragraph_format.space_after = Pt(2 if cartao else 6)
        h.paragraph_format.keep_with_next = True
    ls = txt.split('\n')
    i, par, capitulos = 0, [], 0

    def fecha():
        if par:
            runs(doc.add_paragraph(), ' '.join(s.strip() for s in par))
            par.clear()

    while i < len(ls):
        l = ls[i]
        s = l.strip()
        if not s:
            fecha(); i += 1; continue
        if s.startswith('```'):
            fecha(); i += 1
            while i < len(ls) and not ls[i].strip().startswith('```'):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.left_indent = Inches(0.3)
                r = p.add_run(ls[i] or ' '); r.font.name = 'Courier New'; r.font.size = Pt(9.5)
                sombra_par(p, 'F2F2F2')
                i += 1
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            i += 1; continue
        m = re.match(r'(#{1,4}) (.*)', s)
        if m:
            fecha()
            nivel = len(m.group(1))
            if nivel == 1:
                doc.add_heading(m.group(2), 0)
            elif nivel == 2:
                if capitulos and not cartao:
                    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
                capitulos += 1
                doc.add_heading(m.group(2), 1)
            else:
                doc.add_heading(m.group(2), nivel - 1)
            i += 1; continue
        if s == '---':
            fecha(); i += 1; continue           # os capítulos já começam numa página nova
        imgs = IMG.findall(s)
        if imgs and IMG.sub('', s).strip() == '':
            fecha()
            larg = 3.6 if len(imgs) == 1 else (LARG - 0.2) / len(imgs)
            p = doc.add_paragraph(); p.alignment = 1
            for _, cam in imgs:
                p.add_run().add_picture(os.path.join(base, cam), width=Inches(larg))
                if len(imgs) > 1:
                    p.add_run('  ')
            leg = doc.add_paragraph(); leg.alignment = 1
            runs(leg, '*%s*' % ' / '.join(a for a, _ in imgs))
            i += 1; continue
        if s.startswith('|'):
            fecha()
            bloco = []
            while i < len(ls) and ls[i].strip().startswith('|'):
                bloco.append(ls[i]); i += 1
            tabela(doc, bloco, cartao); continue
        m = re.match(r'(- |\d+\. )(.*)', s)
        if m:
            fecha()
            recuo = len(l) - len(l.lstrip())
            item = [m.group(2)]
            i += 1
            while i < len(ls) and ls[i].startswith(' ' * (recuo + 2)) and ls[i].strip() and \
                    not re.match(r'(- |\d+\. |!\[|```)', ls[i].strip()):
                item.append(ls[i].strip()); i += 1
            texto = ' '.join(item)
            if m.group(1) == '- ':
                p = doc.add_paragraph(style='List Bullet 2' if recuo else 'List Bullet')
                p.paragraph_format.space_after = Pt(3); runs(p, texto)
            else:
                numerado(doc, m.group(1).strip(), texto)
            continue
        par.append(l); i += 1
    fecha()
    doc.save(saida)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--cartao']
    if len(args) != 2:
        sys.exit(__doc__)
    entrada = args[0]
    docx(open(entrada).read(), args[1], os.path.dirname(os.path.abspath(entrada)), '--cartao' in sys.argv)
    print(args[1])
