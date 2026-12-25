"""Casos reales para probar la detección de cambios sin red ni cuota.

Cada caso arma en una carpeta temporal un volcán con escenas de fondo sin nada
nuevo y, al final, la escena real guardada en fixtures/detector.
"""
from pathlib import Path

import numpy as np
from PIL import Image

import change_analysis as ca

FIX = Path(__file__).parent / "fixtures" / "detector"
FECHAS_FONDO = [f"2026-09-{d:02d}" for d in (1, 6, 11, 16, 21, 26)]
TERRENO = (70, 80, 60)


def _leer(ruta):
    return np.array(Image.open(ruta)) if ruta.exists() else None


def guardar(carpeta, fecha, termica, rgb=None, scl=None):
    carpeta.mkdir(parents=True, exist_ok=True)
    Image.fromarray(termica).save(carpeta / f"{fecha}_ThermalFalseColor.png")
    if rgb is not None:
        Image.fromarray(rgb).save(carpeta / f"{fecha}_RGB.png")
    if scl is not None:
        Image.fromarray(scl).save(carpeta / f"{fecha}_SCL.png")


def aislar(monkeypatch, raiz):
    """Apunta el análisis a carpetas temporales: ni lee ni escribe el repo."""
    s2, ls, sal = raiz / "sentinel2", raiz / "landsat", raiz / "salida"
    for p in (s2, ls, sal):
        p.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(ca, "SENTINEL_DIR", str(s2))
    monkeypatch.setattr(ca, "OUTPUT_DIR", str(sal))
    monkeypatch.setitem(ca.SENSORES["sentinel2"], "base_dir", str(s2))
    monkeypatch.setitem(ca.SENSORES["landsat"], "base_dir", str(ls))
    return s2, ls


class Caso:
    def __init__(self, monkeypatch, raiz, volcan, fecha, foco_px=0, solo_crater=False):
        self.volcan, self.fecha = volcan, fecha
        base = FIX / f"{volcan}_{fecha}"
        self.termica = _leer(Path(f"{base}_ThermalFalseColor.png"))
        self.rgb = _leer(Path(f"{base}_RGB.png"))
        self.scl = _leer(Path(f"{base}_SCL.png"))
        if foco_px:
            c, m = self.termica.shape[0] // 2, foco_px // 2
            self.termica[c - m:c + m, c - m:c + m] = (255, 60, 20)
        t = self.termica.astype(float) / 255
        r, g = t[..., 0], t[..., 1]
        self.calientes = ((r - g) / np.maximum(r + g, 1e-6) > 0.30) & (r > 0.35)
        if solo_crater:
            k = self.scl.shape[0]
            tapada = np.full_like(self.scl, 9)
            a, b = int(k * .45), int(k * .55)
            tapada[a:b, a:b] = self.scl[a:b, a:b]
            self.scl = tapada
        s2, _ = aislar(monkeypatch, raiz)
        fondo = np.full_like(self.termica, TERRENO)
        if self.calientes.any():        # mismo terreno, sin el foco
            fondo = self.termica.copy()
            fondo[self.calientes] = np.median(self.termica.reshape(-1, 3), axis=0)
        for f in FECHAS_FONDO:
            guardar(s2 / volcan, f, fondo, self.rgb, np.full((50, 50), 5, np.uint8))
        guardar(s2 / volcan, fecha, self.termica, self.rgb, self.scl)

    def analizar(self, sensor="sentinel2"):
        return ca.analizar_cambio_volcan(self.volcan, sensor=sensor)

    def combinado(self):
        return ca.analizar_volcan_multisensor(self.volcan)


def caso_landsat(monkeypatch, raiz, volcan, fecha, combinado=False):
    """Análisis Landsat de la escena guardada, sobre un fondo plano y despejado."""
    _, ls = aislar(monkeypatch, raiz)
    carpeta = ls / volcan
    carpeta.mkdir(parents=True)
    termica = Image.open(FIX / f"{volcan}_{fecha}_THERMAL.png")
    lado = termica.size[0]
    for f in FECHAS_FONDO:
        Image.fromarray(np.full((lado, lado, 3), (102, 102, 153), np.uint8)).save(carpeta / f"{f}_THERMAL.png")
        Image.fromarray(np.zeros((lado, lado), np.uint8)).save(carpeta / f"{f}_NUBE.png")
    termica.save(carpeta / f"{fecha}_THERMAL.png")
    nube = _leer(FIX / f"{volcan}_{fecha}_NUBE.png")
    if nube is not None:
        Image.fromarray(nube).save(carpeta / f"{fecha}_NUBE.png")
    swir = _leer(FIX / f"{volcan}_{fecha}_SWIR.png")
    if swir is not None:
        Image.fromarray(swir).save(carpeta / f"{fecha}_SWIR.png")
    if combinado:
        return ca.analizar_volcan_multisensor(volcan)
    return ca.analizar_cambio_volcan(volcan, sensor="landsat")
