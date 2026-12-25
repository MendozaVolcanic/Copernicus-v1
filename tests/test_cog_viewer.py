"""Mapa interactivo: NDVI y rescale descuentan el desfase de cada producto.

Ejecuta con node el JS real de la página. Los valores son del bosque en
(-71.80, -39.50), leídos de Planetary Computer el 2026-12-25.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = (Path(__file__).parent.parent / "docs" / "experimental" / "cog_viewer.html").read_text(encoding="utf-8")


def _parametros(sensor, banda, linea_base=None):
    if not shutil.which("node"):
        pytest.skip("node no está instalado")
    js = HTML[HTML.index("const BAND_CONFIG"):HTML.index("// Leyenda de colores por banda")]
    item = {"properties": {"s2:processing_baseline": linea_base} if linea_base else {}}
    js += (f"\nconsole.log(JSON.stringify(parametrosBanda(BAND_CONFIG['{sensor}'].{banda}, "
           f"{json.dumps(item)}, '{sensor}')))")
    # por stdin: en Windows el texto con acentos en argumentos no es confiable
    out = subprocess.run(["node", "-"], input=js, capture_output=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


@pytest.mark.parametrize("sensor,base,valores,esperado", [
    ("sentinel-2-l2a", "05.13", {"B04": 1218, "B08": 4313}, 0.8765),
    ("sentinel-2-l2a", None, {"B04": 1218, "B08": 4313}, 0.8765),
    ("sentinel-2-l2a", "02.12", {"B04": 126, "B08": 2610}, 0.9079),
    ("landsat-c2-l2", None, {"red": 7808, "nir08": 17021}, 0.8959),
])
def test_ndvi_del_bosque(sensor, base, valores, esperado):
    expresion = _parametros(sensor, "ndvi", base)["expression"]
    assert eval(expresion, {}, valores) == pytest.approx(esperado, abs=1e-3)


@pytest.mark.parametrize("banda", ["rgb", "swir", "thermal"])
@pytest.mark.parametrize("base,rescale", [("05.13", "1000,4000"), ("04.00", "1000,4000"), ("03.01", "0,3000")])
def test_rescale_sentinel2_parte_en_reflectancia_cero(banda, base, rescale):
    assert _parametros("sentinel-2-l2a", banda, base)["rescale"] == rescale


def test_paneles_dentro_de_la_zona_del_mapa():
    zona = HTML[HTML.index('<div class="mapa-zona">'):HTML.index("<!-- /mapa-zona -->")]
    for panel in ('class="bandas-panel"', 'id="sidebar"', 'id="cog-info"'):
        assert panel in zona


def test_sin_voseo():
    assert not re.search(r"\b(explorá|usá|probá|subí)\b", HTML, re.I)
