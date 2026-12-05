"""python-pptx helpers: clean 16:9 executive deck, action titles, one chart per slide, synthetic-data footer."""
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

NAVY, ORANGE, GREY, DARK = RGBColor(0x1F, 0x4E, 0x79), RGBColor(0xE0, 0x7B, 0x39), RGBColor(0x77, 0x77, 0x77), RGBColor(0x22, 0x22, 0x22)
FOOT = "Fictional synthetic data - illustrative portfolio project, not real insurance data or any company's results"


def new():
    p = Presentation(); p.slide_width, p.slide_height = Inches(13.333), Inches(7.5); return p


def _tb(slide, x, y, w, h, text, size=14, bold=False, color=DARK, align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.text = text; para = tf.paragraphs[0]; para.font.size = Pt(size); para.font.bold = bold; para.font.color.rgb = color
    if align: para.alignment = align
    return tb


def _footer(slide, n):
    _tb(slide, 0.5, 7.05, 11.5, 0.3, FOOT, 9, color=GREY); _tb(slide, 12.2, 7.05, 0.7, 0.3, str(n), 9, color=GREY, align=PP_ALIGN.RIGHT)


def _notes(slide, notes):
    if notes: slide.notes_slide.notes_text_frame.text = notes


def title_slide(prs, title, subtitle, note):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.35)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    _tb(s, 0.8, 2.2, 11.5, 1.6, title, 38, True, NAVY); _tb(s, 0.8, 4.0, 11.5, 0.8, subtitle, 20, color=DARK)
    _tb(s, 0.8, 5.2, 11.5, 0.8, note, 13, color=ORANGE, bold=True); _footer(s, 1); return s


def bullets(slide, items, x, y, w, h, size=16):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        head, _, rest = it.partition("||")
        r = para.add_run(); r.text = "• " + head; r.font.size = Pt(size); r.font.bold = bool(rest); r.font.color.rgb = NAVY if rest else DARK
        if rest:
            r2 = para.add_run(); r2.text = rest; r2.font.size = Pt(size); r2.font.color.rgb = DARK
        para.space_after = Pt(8)


def content_slide(prs, n, headline, items, image=None, notes=None, image_w=7.4):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _tb(s, 0.5, 0.3, 12.3, 1.0, headline, 26, True, NAVY)
    ln = s.shapes.add_shape(1, Inches(0.5), Inches(1.3), Inches(12.3), Emu(19050)); ln.fill.solid(); ln.fill.fore_color.rgb = ORANGE; ln.line.fill.background()
    if image:
        bullets(s, items, 0.5, 1.6, 12.3 - image_w - 0.3, 5.2, 15)
        pic = s.shapes.add_picture(image, Inches(12.8 - image_w), Inches(1.55)); r = pic.width / pic.height
        mw, mh = image_w, 5.3
        if mw / mh > r: pic.height = Inches(mh); pic.width = int(Inches(mh) * r)
        else: pic.width = Inches(mw); pic.height = int(Inches(mw) / r)
        pic.left = Inches(12.8) - pic.width
    else:
        bullets(s, items, 0.7, 1.6, 11.8, 5.2, 18)
    _footer(s, n); _notes(s, notes); return s


def table_slide(prs, n, headline, header, rows, notes=None, col_w=None):
    s = prs.slides.add_slide(prs.slide_layouts[6]); _tb(s, 0.5, 0.3, 12.3, 1.0, headline, 26, True, NAVY)
    shp = s.shapes.add_table(len(rows) + 1, len(header), Inches(0.6), Inches(1.7), Inches(12.1), Inches(0.45 * (len(rows) + 1))); t = shp.table
    for j, h in enumerate(header):
        c = t.cell(0, j); c.text = h; c.text_frame.paragraphs[0].font.size = Pt(13); c.text_frame.paragraphs[0].font.bold = True
    for i, r in enumerate(rows, start=1):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = str(v); c.text_frame.paragraphs[0].font.size = Pt(13)
    if col_w:
        for j, w in enumerate(col_w): t.columns[j].width = Inches(w)
    _footer(s, n); _notes(s, notes); return s
