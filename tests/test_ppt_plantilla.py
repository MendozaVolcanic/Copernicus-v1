"""PPT mensual sobre la plantilla institucional 16:9.

Que prueba: que la plantilla publicada trae la lamina molde esperada y ningun
dato de personas, y que los dos caminos (ppt_generator.py y docs/ppt_builder.html,
via docs/lib/ppt_lamina.js) escriben los mismos textos, dejan el color verdadero a
la izquierda y el falso color a la derecha, y conservan los GIF animados.
No mide pixeles: eso se reviso exportando laminas con PowerPoint.
"""
import io
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from PIL import Image
from pptx import Presentation

import ppt_generator as pg

RAIZ = Path(__file__).parent.parent
PLANTILLA = RAIZ / "docs" / "plantillas" / "Cambios_morfologicos.pptx"
LAMINA_JS = RAIZ / "docs" / "lib" / "ppt_lamina.js"
HTML = (RAIZ / "docs" / "ppt_builder.html").read_text(encoding="utf-8")

CASOS = [
    # volcan, desde, hasta, titulo, tamano, periodo, mes
    ("Villarrica", "2026-12-02", "2026-12-30",
     "Villarrica: cambios morfológicos y anomalías térmicas", 24,
     "2 al 30 de diciembre de 2026", "diciembre 2026"),
    ("Lascar", "2026-11-26", "2026-12-25",
     "Lascar: cambios morfológicos y anomalías térmicas", 24,
     "26 de noviembre al 25 de diciembre de 2026", "diciembre 2026"),
    ("Puyehue - Cordon Caulle", "2026-12-28", "2027-01-05",
     "Puyehue - Cordon Caulle: cambios morfológicos y anomalías térmicas", 20,
     "28 de diciembre de 2026 al 5 de enero de 2027", "enero 2027"),
    ("Nevados_de_Chillan_Crater_Nicanor", "2026-12-05", "2026-12-05",
     "Nevados de Chillan Crater Nicanor: cambios morfológicos y anomalías térmicas", 17,
     "5 de diciembre de 2026", "diciembre 2026"),
]


def _gif(ruta, colores):
    cuadros = [Image.new("RGB", (80, 80), c) for c in colores]
    cuadros[0].save(ruta, save_all=True, append_images=cuadros[1:], duration=1000, loop=0)
    return Path(ruta).read_bytes()


def _figuras(slide):
    return {s.name: s for s in slide.shapes}


def _textos(slide):
    return "\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)


# ---------------------------------------------------------------- plantilla

def test_plantilla_16_9_con_una_lamina_molde():
    prs = Presentation(PLANTILLA)
    assert prs.slide_width / prs.slide_height == pytest.approx(16 / 9)
    assert len(prs.slides) == 1
    slide = prs.slides[0]
    assert slide.slide_layout.name == "5_Dos objetos"
    assert set(re.findall(r"\{\{\w+\}\}", _textos(slide))) == {
        "{{TITULO}}", "{{PERIODO}}", "{{VOLCAN}}", "{{MES}}"}
    assert "No se registran cambios morfológicos ni anomalías térmicas" in _textos(slide)


def test_plantilla_nada_se_tapa_ni_se_sale():
    prs = Presentation(PLANTILLA)
    f = _figuras(prs.slides[0])
    cajas = {}
    for nombre, s in f.items():
        cajas[nombre] = (s.left, s.top, s.left + s.width, s.top + s.height)
        x0, y0, x1, y1 = cajas[nombre]
        assert x0 >= 0 and x1 <= prs.slide_width
        assert y0 >= 0.6 * 914400      # debajo del logo superior
        assert y1 <= 6.95 * 914400     # sobre la franja inferior
    nombres = list(cajas)
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            A, B = cajas[a], cajas[b]
            assert A[2] <= B[0] or B[2] <= A[0] or A[3] <= B[1] or B[3] <= A[1], (a, b)
    # cada imagen centrada bajo su pie, falso color a la derecha
    for img, pie, texto in (("GIF_RGB", "PIE_RGB", "color verdadero"),
                            ("GIF_FALSO_COLOR", "PIE_FALSO_COLOR", "falso color")):
        assert texto in f[pie].text_frame.text
        assert abs((f[img].left + f[img].width / 2) - (f[pie].left + f[pie].width / 2)) < 10000
        assert f[img].width == f[img].height
    assert f["GIF_RGB"].left < f["GIF_FALSO_COLOR"].left


def test_plantilla_publica_sin_datos_de_personas():
    with zipfile.ZipFile(PLANTILLA) as z:
        nombres = z.namelist()
        for prohibido in ("customXml", "authors", "changesInfo", "comment", "thumbnail",
                          "docProps/custom", ".fntdata"):
            assert not [n for n in nombres if prohibido.lower() in n.lower()], prohibido
        for n in nombres:
            if n.endswith((".xml", ".rels")):
                xml = z.read(n).decode("utf-8")
                assert not re.search(r"userId|@sernageomin|providerId", xml, re.I), n
    p = Presentation(PLANTILLA).core_properties
    assert (p.author, p.last_modified_by) == ("Copernicus-v1", "Copernicus-v1")


# ---------------------------------------------------------------- textos, los dos caminos

@pytest.mark.parametrize("volcan,desde,hasta,titulo,tam,periodo,mes", CASOS)
def test_textos_python(volcan, desde, hasta, titulo, tam, periodo, mes):
    t = pg.textos_lamina(volcan, desde, hasta)
    assert t["TITULO"] == titulo
    assert t["PERIODO"] == periodo
    assert t["MES"] == mes
    assert t["VOLCAN"] == volcan.replace("_", " ")
    assert pg.tamano_titulo(titulo) == tam


@pytest.fixture(scope="module")
def js():
    if not shutil.which("node"):
        pytest.skip("node no disponible")
    base = zipfile.ZipFile(PLANTILLA)
    entrada = {
        "slide": base.read("ppt/slides/slide1.xml").decode(),
        "rels": base.read("ppt/slides/_rels/slide1.xml.rels").decode(),
        "presRels": base.read("ppt/_rels/presentation.xml.rels").decode(),
        "casos": [c[:3] for c in CASOS],
    }
    codigo = """
const L = require(process.argv[1]);
const e = JSON.parse(require('fs').readFileSync(0, 'utf8'));
let error = null;
try { L.construirSlideXml(e.slide.replace('</p:sld>', '{{OTRA}}</p:sld>'), 'X', '2026-12-01', '2026-12-02'); }
catch (x) { error = x.message; }
console.log(JSON.stringify({
  textos: e.casos.map(c => L.textosLamina(...c)),
  slides: e.casos.map(c => L.construirSlideXml(e.slide, ...c)),
  escapado: L.construirSlideXml(e.slide, "A & $1 <b>", '2026-12-01', '2026-12-02'),
  rels: L.construirRelsXml(e.slide, e.rels, 'gif_rgb_1.gif', 'gif_thm_1.gif'),
  gifsMolde: L.gifsMolde(e.slide, e.rels),
  presRels: L.quitarRelsDeSlides(e.presRels),
  error,
}));
"""
    r = subprocess.run(["node", "-e", codigo, str(LAMINA_JS)], input=json.dumps(entrada),
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_textos_js_iguales_a_python(js):
    assert js["textos"] == [pg.textos_lamina(*c[:3]) for c in CASOS]


def test_slide_js_completo(js):
    for caso, xml in zip(CASOS, js["slides"]):
        assert "{{" not in xml
        assert caso[3] in xml and xml.count(caso[5]) == 2
        assert f'sz="{caso[4] * 100}"' in xml
    assert "A &amp; $1 &lt;b&gt;: cambios" in js["escapado"]
    assert js["error"] and "{{OTRA}}" in js["error"]


def test_rels_js_cada_gif_en_su_lugar(js):
    destinos = dict(re.findall(r'Id="(\w+)"[^>]*Target="([^"]+)"', js["rels"]))
    slide = js["slides"][0]
    for nombre, gif in (("GIF_RGB", "gif_rgb_1.gif"), ("GIF_FALSO_COLOR", "gif_thm_1.gif")):
        rid = re.search(rf'name="{nombre}".*?r:embed="(\w+)"', slide, re.S).group(1)
        assert destinos[rid] == f"../media/{gif}"
    assert any("slideLayout" in d for d in destinos.values())
    with zipfile.ZipFile(PLANTILLA) as z:
        assert len(js["gifsMolde"]) == 2 and set(js["gifsMolde"]) <= set(z.namelist())
        assert re.search(r'Extension="gif"', z.read("[Content_Types].xml").decode())
    assert "slides/slide" not in js["presRels"] and "slideMaster" in js["presRels"]


def test_builder_usa_la_lamina_compartida():
    assert '<script src="lib/ppt_lamina.js"></script>' in HTML
    assert "plantillas/Cambios_morfologicos.pptx" in HTML
    assert "image6.gif" not in HTML and "slideLayout3" not in HTML


# ---------------------------------------------------------------- generador Python

@pytest.fixture
def repo_falso(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pg, "PLANTILLA_PATH", str(PLANTILLA))
    gifs = {}
    for v, (a, b) in {"Villarrica": ("white", "red"), "Lascar": ("green", "blue")}.items():
        d = tmp_path / "docs" / "sentinel2" / v / "timelapses_ppt"
        d.mkdir(parents=True)
        gifs[v] = (_gif(d / f"{v}_RGB_2026-12-02_2026-12-30.gif", [a, "gray"]),
                   _gif(d / f"{v}_ThermalFalseColor_2026-12-02_2026-12-30.gif", [b, "black"]))
    return gifs


def _comprobar_lamina(slide, volcan, gifs):
    f = _figuras(slide)
    assert "{{" not in _textos(slide)
    assert f"volcán {volcan} durante el mes de diciembre 2026" in _textos(slide)
    assert f["GIF_RGB"].image.blob == gifs[0]
    assert f["GIF_FALSO_COLOR"].image.blob == gifs[1]
    for n in ("GIF_RGB", "GIF_FALSO_COLOR"):
        assert Image.open(io.BytesIO(f[n].image.blob)).n_frames == 2


def test_ppt_individual(repo_falso):
    ruta = pg.generar_ppt("Villarrica")
    _comprobar_lamina(Presentation(ruta).slides[0], "Villarrica", repo_falso["Villarrica"])
    with zipfile.ZipFile(ruta) as z:   # los GIF grises del molde no viajan
        assert len([n for n in z.namelist() if n.endswith(".gif")]) == 2


def test_ppt_combinado(repo_falso):
    rutas = [pg.generar_ppt(v) for v in ("Villarrica", "Lascar")]
    prs = Presentation(pg.generar_ppt_combinado(rutas, "2026-12-02", "2026-12-30"))
    assert prs.slide_width / prs.slide_height == pytest.approx(16 / 9)
    assert len(prs.slides) == 2
    for slide, v in zip(prs.slides, ("Villarrica", "Lascar")):
        _comprobar_lamina(slide, v, repo_falso[v])


def test_plantilla_sin_molde_falla_en_vez_de_salir_mal(repo_falso, tmp_path, monkeypatch):
    prs = Presentation(PLANTILLA)
    f = _figuras(prs.slides[0])["GIF_RGB"]
    f._element.getparent().remove(f._element)
    prs.save(tmp_path / "rota.pptx")
    monkeypatch.setattr(pg, "PLANTILLA_PATH", str(tmp_path / "rota.pptx"))
    with pytest.raises(ValueError, match="GIF_RGB"):
        pg.generar_ppt("Villarrica")
