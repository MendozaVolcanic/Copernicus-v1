"""Nube y focos: casos reales de octubre a diciembre de 2026 (ver tasks/PLAN_DETECTOR_2026-12-25.md)."""
import numpy as np
import pytest

import change_analysis as ca
from tests.casos_detector import TERRENO, Caso, aislar, guardar
from mascara_nube import leer_scl, mascara_s2
from scripts.bajar_scl import componer, pendientes

CRUCES = ["Antuco", "Chaiten", "Copahue", "Michinmahuida", "Nevados de Chillan"]


@pytest.fixture
def caso(monkeypatch, tmp_path):
    return lambda volcan, fecha, **k: Caso(monkeypatch, tmp_path, volcan, fecha, **k)


@pytest.fixture
def volcan_sintetico(monkeypatch, tmp_path):
    """Crea 'Prueba' con una escena por valor de `nubes` (porcentaje); la última es la nueva."""
    s2, _ = aislar(monkeypatch, tmp_path)

    def crear(nubes):
        for i, n in enumerate(nubes):
            scl = np.full((100, 100), 5, np.uint8)
            scl[:n] = 9
            guardar(s2 / "Prueba", f"2026-11-{i + 1:02d}", np.full((100, 100, 3), TERRENO, np.uint8), scl=scl)
        return f"2026-11-{len(nubes):02d}"
    return crear


# ----------------------------- Nube -----------------------------------------

@pytest.mark.parametrize("volcan", CRUCES)
def test_cruce_que_era_nube_sale_nublado(volcan, caso):
    r = caso(volcan, "2026-12-23").analizar()
    assert r["estado"] == "NUBLADO"
    assert r["nube_fuente"] == "SCL"


def test_melimoyu_en_el_limite_no_da_confianza_alta(caso):
    r = caso("Melimoyu", "2026-12-23").analizar()
    assert r["nube_pct"] >= 79 and r["confianza"] == "BAJA"


def test_foco_real_no_es_nube(caso):
    c = caso("Villarrica", "2026-11-23")
    scl = leer_scl(ca.SENTINEL_DIR + "/Villarrica", c.fecha, c.termica.shape[:2])
    nube, _, fuente = mascara_s2(c.termica, c.rgb, scl)
    assert fuente == "SCL"
    assert c.calientes.sum() == 254 and not nube[c.calientes].any()


def test_sin_scl_usa_color_y_lo_dice(caso):
    c = caso("Antuco", "2026-12-23")
    nube, _, fuente = mascara_s2(c.termica, c.rgb, None)
    assert fuente == "color" and nube.mean() > 0.8


def test_sin_dato_no_cuenta_como_nube():
    negra = np.zeros((20, 20, 3), np.uint8)
    nube, vacio, _ = mascara_s2(negra, negra, np.zeros((20, 20), np.uint8))
    assert not nube.any() and vacio.all()


def test_componer_toma_el_primer_valor_valido():
    assert componer([np.array([0, 8]), np.array([4, 4])]).tolist() == [4, 8]


def test_pendientes_parte_por_la_mas_nueva_y_salta_las_que_tienen_scl(volcan_sintetico):
    from pathlib import Path
    volcan_sintetico([0, 0, 0])
    carpeta = Path(ca.SENTINEL_DIR)
    (carpeta / "Prueba" / "2026-11-01_SCL.png").unlink()
    (carpeta / "Prueba" / "2026-11-03_SCL.png").unlink()
    assert pendientes(str(carpeta), ["Prueba"]) == [("Prueba", "2026-11-03"), ("Prueba", "2026-11-01")]


def test_fondo_se_arma_con_escenas_despejadas(volcan_sintetico):
    ultima = volcan_sintetico([0, 100, 0, 100, 0, 100, 0])
    assert ca.fechas_de_fondo("Prueba", "sentinel2", ultima) == ["2026-11-01", "2026-11-03", "2026-11-05"]


def test_menos_de_tres_despejadas_es_sin_datos(volcan_sintetico):
    volcan_sintetico([0, 100, 100, 0, 0])
    r = ca.analizar_cambio_volcan("Prueba")
    assert r["estado"] == "SIN_DATOS" and "despejadas" in r["detalle"]


def test_mediana_ignora_los_pixeles_tapados():
    pila = np.array([[[[10, 10, 10]]], [[[20, 20, 20]]], [[[250, 250, 250]]]], np.uint8)
    tapados = np.array([[[False]], [[False]], [[True]]])
    mediana, hay = ca.mediana_valida(pila, tapados)
    assert mediana[0, 0].tolist() == [15, 15, 15] and hay.all()
