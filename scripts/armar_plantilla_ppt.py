"""Arma docs/plantillas/Cambios_morfologicos.pptx desde la plantilla institucional.

Uso:  python scripts/armar_plantilla_ppt.py RUTA_PLANTILLA_INSTITUCIONAL.pptx

Se corre a mano solo cuando cambia la plantilla institucional. Deja una lamina
molde (diseno "5_Dos objetos") que llenan ppt_generator.py y docs/lib/ppt_lamina.js:
textos con marcas {{...}} y dos GIF de relleno llamados GIF_RGB y GIF_FALSO_COLOR.

El repo es publico: el original trae nombres y cuentas de personas (autores de
comentarios, historial de cambios, metadatos de SharePoint) y fuentes con licencia.
Nada de eso pasa a la salida; lo vigila tests/test_ppt_plantilla.py.
"""
import io
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

SALIDA = Path(__file__).parent.parent / "docs" / "plantillas" / "Cambios_morfologicos.pptx"
RELS_FUERA = re.compile(r"/(customXml|authors|commentAuthors|changesInfo|font|custom-properties|thumbnail)$")
LADO = 4.35                       # pulgadas; imagenes cuadradas
CENTROS = {"RGB": 3.5, "FALSO_COLOR": 13.333 - 3.5}


def quitar_rels(rels):
    for rid in [r for r, rel in rels.items() if RELS_FUERA.search(rel.reltype)]:
        rels.pop(rid)


def gif_relleno(gris):
    b = io.BytesIO()
    Image.new("RGB", (100, 100), (gris,) * 3).save(b, "GIF")
    b.seek(0)
    return b


def caja(slide, nombre, x, y, ancho, alto, lineas, pt):
    t = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(ancho), Inches(alto))
    t.name = nombre
    tf = t.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_top = tf.margin_bottom = 0
    for i, (texto, negrita) in enumerate(lineas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = texto
        r.font.size = Pt(pt)
        r.font.bold = negrita
        r.font.color.rgb = RGBColor(0x26, 0x26, 0x26)


def main(origen):
    prs = Presentation(origen)

    ids = prs.slides._sldIdLst
    for s in list(ids):
        prs.part.rels.pop(s.rId)
        ids.remove(s)
    quitar_rels(prs.part.rels)
    quitar_rels(prs.part.package._rels)
    raiz = prs.part._element
    for e in raiz.findall("{*}embeddedFontLst"):
        raiz.remove(e)
    raiz.attrib.pop("embedTrueTypeFonts", None)
    cp = prs.core_properties
    cp.author = cp.last_modified_by = "Copernicus-v1"
    cp.title = "Cambios morfológicos y anomalías térmicas"

    diseno = next(l for l in prs.slide_layouts if l.name == "5_Dos objetos")
    slide = prs.slides.add_slide(diseno)
    for ph in list(slide.placeholders):
        if ph.placeholder_format.idx != 12:      # quedan vacios: estorbarian
            ph._element.getparent().remove(ph._element)
    titulo = slide.placeholders[12]
    titulo.name = "TITULO"
    titulo.left, titulo.top, titulo.width, titulo.height = (
        Inches(0.91), Inches(0.62), Inches(11.51), Inches(0.5))
    p = titulo.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "{{TITULO}}"
    r.font.size = Pt(24)

    for tipo, pie, alt, gris in (
        ("RGB", "Sentinel-2 L2A, color verdadero", "Secuencia Sentinel-2 en color verdadero", 200),
        ("FALSO_COLOR", "Sentinel-2 L2A, falso color (SWIR)", "Secuencia Sentinel-2 en falso color SWIR", 120),
    ):
        cx = CENTROS[tipo]
        caja(slide, f"PIE_{tipo}", cx - 2.9, 1.17, 5.8, 0.48, [(pie, True), ("{{PERIODO}}", False)], 13)
        pic = slide.shapes.add_picture(gif_relleno(gris), Inches(cx - LADO / 2), Inches(1.7),
                                       Inches(LADO), Inches(LADO))
        pic.name = f"GIF_{tipo}"
        pic._element.nvPicPr.cNvPr.set("descr", alt)

    caja(slide, "CONCLUSION", 0.91, 6.12, 11.51, 0.62, [
        ("No se registran cambios morfológicos ni anomalías térmicas desde imágenes Sentinel 2 L2A.", True),
        ("No se registran datos asociados a actividad superficial en volcán {{VOLCAN}} "
         "durante el mes de {{MES}}", True),
    ], 15)
    prs.save(SALIDA)
    print(f"{SALIDA} ({SALIDA.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main(sys.argv[1])
