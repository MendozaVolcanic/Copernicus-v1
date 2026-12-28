"""Nube y focos: casos reales de octubre a diciembre de 2026 (ver tasks/PLAN_DETECTOR_2026-12-25.md)."""
import numpy as np
import pytest

import change_analysis as ca
from tests.casos_detector import FIX, TERRENO, Caso, aislar, caso_landsat, guardar
import mascara_nube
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


# ----------------------------- Focos ----------------------------------------

@pytest.mark.parametrize("volcan,fecha,px,m2", [
    ("Villarrica", "2026-11-23", 254, 1588),
    ("Nevados_de_Chillan_Crater_Nicanor", "2026-10-24", 224, 2016),
])
def test_foco_completo(volcan, fecha, px, m2, caso):
    r = caso(volcan, fecha).analizar()
    assert r["nhi_stats"]["n_hot_pixels_nhi"] == px
    assert r["nhi_stats"]["n_hot_pixels_nhi_strict"] > 0
    assert r["foco"]["area_m2"] == pytest.approx(m2, abs=1)


def test_foco_sobre_nieve_no_pierde_pixeles(caso):
    r = caso("Mocho-Choshuenco", "2026-12-15", foco_px=24).analizar()
    assert r["nhi_stats"]["n_hot_pixels_nhi"] == 576


@pytest.mark.parametrize("volcan,fecha", [("Guallatiri", "2026-12-21"), ("Tatara-San Pedro", "2026-12-13")])
def test_borde_de_nube_no_es_foco(volcan, fecha, caso):
    c = caso(volcan, fecha)
    assert c.calientes.sum() > 40
    assert c.analizar()["foco"] is None


def test_foco_en_un_claro_de_escena_tapada(caso):
    r = caso("Villarrica", "2026-11-23", solo_crater=True).analizar()
    assert r["nube_pct"] > 80 and r["foco"] is not None
    assert r["estado"] == "ATENCION"


# Escenas reales de noviembre y diciembre de 2026: se conservan los 500 m alrededor
# del foco y el resto va plano, para que las imágenes pesen poco.

@pytest.mark.parametrize("volcan,fecha", [
    ("Isluga", "2026-12-26"), ("Puyehue - Cordon Caulle", "2026-12-20"),
    ("Nevado de Longavi", "2026-11-23"), ("Mocho-Choshuenco", "2026-12-18")])
def test_borde_de_nube_saturado_y_lejos_del_crater_no_es_foco(volcan, fecha, caso):
    c = caso(volcan, fecha)
    assert (c.calientes & (c.termica[..., 0] == 255)).any()
    assert c.analizar()["foco"] is None


@pytest.mark.parametrize("volcan,fecha", [
    ("Nevados_de_Chillan_Crater_Nicanor", "2026-11-30"),    # la SCL marca nube en todo el foco
    ("Nevados de Chillan", "2026-12-10"),                   # penacho pegado al foco
    ("Nevados de Chillan", "2026-11-27")])                  # flanco, a unos 900 m del cráter, despejado
def test_foco_real_bajo_nube_o_en_el_flanco_se_conserva(volcan, fecha, caso):
    assert caso(volcan, fecha).analizar()["foco"] is not None


def _escena_con_focos(*esquinas):
    t = np.full((200, 200, 3), TERRENO, np.uint8)
    for y, x, lado in esquinas:
        t[y:y + lado, x:x + lado] = (255, 60, 20)
    return t


def test_un_borde_de_nube_mas_grande_no_esconde_el_foco_del_crater():
    t = _escena_con_focos((98, 98, 5), (10, 10, 12))
    nube = np.zeros((200, 200), bool)
    nube[:40, :40] = True
    f = ca.buscar_foco(t, 100.0, nube=nube)
    assert (f["fila"], f["columna"]) == (100, 100)


def test_colada_que_parte_del_crater_se_conserva_aunque_toque_nube():
    t = _escena_con_focos((98, 98, 5))
    t[100:103, 100:190] = (255, 60, 20)
    nube = np.zeros((200, 200), bool)
    nube[:, 150:] = True
    assert ca.buscar_foco(t, 100.0, nube=nube)["columna"] > 120


FOCO = {"area_m2": 1588, "area_saturada_m2": 400, "fila": 396, "columna": 394}


@pytest.mark.parametrize("estado,consistente,foco,esperado", [
    ("ATENCION", False, FOCO, "ATENCION"),
    ("ALERTA", False, FOCO, "ATENCION"),
    ("ATENCION", False, None, "NORMAL"),
    ("ALERTA", False, None, "ATENCION"),
    ("ALERTA", True, FOCO, "ALERTA"),
])
def test_consistencia(estado, consistente, foco, esperado):
    assert ca.aplicar_consistencia(estado, "x", consistente, foco)[0] == esperado


@pytest.mark.parametrize("volcan,fecha", [
    ("Villarrica", "2026-11-23"), ("Nevados_de_Chillan_Crater_Nicanor", "2026-10-24")])
def test_titular_combinado_nombra_el_foco_y_su_fecha(volcan, fecha, caso):
    r = caso(volcan, fecha).combinado()
    assert r["estado"] in ("ATENCION", "ALERTA")
    assert r["detalle"].startswith("Foco") and fecha in r["detalle"]


def test_titular_nombra_el_foco_una_sola_vez(caso):
    assert caso("Villarrica", "2026-11-23", solo_crater=True).combinado()["detalle"].lower().count("foco") == 1


def test_titular_parte_por_el_foco_aunque_decida_landsat(caso, monkeypatch):
    c = caso("Villarrica", "2026-11-23")
    real = ca.analizar_cambio_volcan
    landsat = {"sensor": "landsat", "estado": "ALERTA", "detalle": "Cambio morfologico", "fecha_nueva": "2026-11-19"}
    monkeypatch.setattr(ca, "analizar_cambio_volcan",
                        lambda v, sensor: landsat if sensor == "landsat" else real(v, sensor=sensor))
    d = c.combinado()["detalle"]
    assert d.startswith("Foco") and "2026-11-23" in d and "Cambio morfologico" in d


# ----------------------------- Landsat --------------------------------------

def test_mascara_landsat_separa_nube_cirro_y_sin_dato():
    nube, sin_dato, fuente = mascara_nube.mascara_landsat(np.array([[0, 1, 2, 255]], np.uint8), (1, 4))
    assert nube.tolist() == [[False, True, False, False]]
    assert sin_dato.tolist() == [[False, False, False, True]]
    assert fuente == "QA"


def test_chillan_landsat_20_dic_sale_nublado(monkeypatch, tmp_path):
    r = caso_landsat(monkeypatch, tmp_path, "Nevados de Chillan", "2026-12-20")
    assert r["estado"] == "NUBLADO" and r["nube_fuente"] == "QA"


def test_landsat_sin_mascara_no_dice_confianza_alta(monkeypatch, tmp_path):
    r = caso_landsat(monkeypatch, tmp_path, "Villarrica", "2026-12-21")
    assert r["confianza"] == "BAJA" and r["nube_fuente"] == "ninguna"
    assert r["nube_pct"] is None      # 0 % diría que está despejado


def test_foco_landsat_bajo_nube_delgada_avisa(monkeypatch, tmp_path):
    """Chillán 2026-12-04: foco y penacho visibles, y la QA marca nube en toda la escena."""
    r = caso_landsat(monkeypatch, tmp_path, "Nevados de Chillan", "2026-12-04")
    assert r["nube_pct"] == 100 and r["foco"] is not None
    assert r["estado"] == "ATENCION"


def test_titular_nombra_el_foco_landsat(monkeypatch, tmp_path):
    d = caso_landsat(monkeypatch, tmp_path, "Nevados de Chillan", "2026-12-04", combinado=True)["detalle"]
    assert d.startswith("Foco") and "Landsat del 2026-12-04" in d and d.lower().count("foco") == 1


def test_borde_de_nube_landsat_no_es_foco():
    swir = ca.cargar_imagen(str(FIX / "Villarrica_2026-12-21_SWIR_borde.png"))
    assert ca.buscar_foco(swir, 6.25, "landsat") is None


def test_pixel_sin_swir1_en_el_borde_de_la_pasada_no_es_foco():
    """Parinacota 2026-12-26: SWIR2 al tope y SWIR1 en cero exacto. Falta una banda, no hay calor."""
    swir = ca.cargar_imagen(str(FIX / "Parinacota_2026-12-26_SWIR_borde.png"))
    assert ((swir[..., 0] == 255) & (swir[..., 1] == 0)).any()
    assert ca.buscar_foco(swir, 6.25 ** 2, "landsat") is None


# ----------------------------- Último foco visto ----------------------------

NUBE, DESPEJADO = 9, 5


@pytest.fixture
def serie(monkeypatch, tmp_path):
    """Serie S2 de 'Villarrica': cada escena es (fecha, hay_foco, clase SCL)."""
    s2, _ = aislar(monkeypatch, tmp_path)

    def crear(*escenas):
        for fecha, hay_foco, scl in escenas:
            t = np.full((200, 200, 3), TERRENO, np.uint8)
            if hay_foco:
                t[96:104, 96:104] = (255, 60, 20)
            guardar(s2 / "Villarrica", fecha, t, scl=np.full((100, 100), scl, np.uint8))
        return ca.analizar_volcan_multisensor("Villarrica")
    return crear


BASE = [(f"2026-11-{d:02d}", False, DESPEJADO) for d in (1, 3, 5)]


def test_nublado_recuerda_el_ultimo_foco(serie):
    r = serie(*BASE, ("2026-12-15", True, DESPEJADO), ("2026-12-18", True, DESPEJADO), ("2026-12-23", False, NUBE))
    assert r["estado"] == "NUBLADO" and r["foco"] is None
    assert r["ultimo_foco"]["fecha"] == "2026-12-18" and r["ultimo_foco"]["sensor"] == "sentinel2"
    assert r["ultimo_foco"]["sin_foco_despues"] is None
    assert r["detalle"].startswith("Ultimo foco visto: 2026-12-18, Sentinel-2.")


def test_dice_si_despues_se_vio_despejado_y_sin_foco(serie):
    r = serie(*BASE, ("2026-12-10", True, DESPEJADO), ("2026-12-15", False, DESPEJADO), ("2026-12-23", False, NUBE))
    assert r["ultimo_foco"]["sin_foco_despues"] == "2026-12-15"
    assert "sin foco el 2026-12-15" in r["detalle"]


def test_nublado_sin_focos_previos_queda_igual(serie):
    r = serie(*BASE, ("2026-12-23", False, NUBE))
    assert r["ultimo_foco"] is None and r["detalle"].startswith("[SENTINEL2] Terreno tapado")


def test_despejado_y_sin_foco_no_cambia_el_titular(serie):
    r = serie(*BASE, ("2026-12-18", True, DESPEJADO), ("2026-12-23", False, DESPEJADO))
    assert r["ultimo_foco"]["fecha"] == "2026-12-18"
    assert "Ultimo foco" not in r["detalle"]


def test_foco_actual_no_repite_el_anterior(serie):
    r = serie(*BASE, ("2026-12-18", True, DESPEJADO), ("2026-12-23", True, DESPEJADO))
    assert r["foco"] is not None and r["ultimo_foco"] is None
