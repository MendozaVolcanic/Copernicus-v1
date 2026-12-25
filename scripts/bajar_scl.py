"""Baja la clasificación de escena (SCL) de las fechas que ya tienen imagen.

Lee la copia pública de Sentinel-2 L2A en AWS (Element84): no pide cuenta y no
gasta unidades de Copernicus. Si algo falla, la fecha queda para la próxima
corrida y el análisis usa mientras tanto la regla de color.

Uso: python scripts/bajar_scl.py [--minutos 10]
"""
import argparse
import glob
import math
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from config_sentinel2 import VOLCANES  # noqa: E402

SENTINEL_DIR = os.path.join(RAIZ, "docs", "sentinel2")
BUSCADOR = "https://earth-search.aws.element84.com/v1/search"
METROS_PIXEL = 20
HILOS = 8


def componer(capas):
    """Junta teselas: en cada píxel queda el primer valor con dato."""
    salida = np.zeros_like(capas[0])
    for capa in capas:
        salida = np.where(salida == 0, capa, salida)
    return salida


def encuadre(volcan):
    """Mismo recuadro que usa sentinel2_downloader.create_bbox."""
    v = VOLCANES[volcan]
    dlat = v["buffer_km"] / 111.0
    dlon = v["buffer_km"] / (111.0 * abs(math.cos(math.radians(v["lat"]))))
    return [v["lon"] - dlon, v["lat"] - dlat, v["lon"] + dlon, v["lat"] + dlat]


def pendientes(base_dir, volcanes):
    """(volcan, fecha) con térmica y sin SCL, de la más nueva a la más vieja."""
    faltan = []
    for volcan in volcanes:
        for ruta in glob.glob(os.path.join(glob.escape(os.path.join(base_dir, volcan)), "*_ThermalFalseColor.png")):
            fecha = os.path.basename(ruta)[:10]
            if not os.path.exists(os.path.join(base_dir, volcan, f"{fecha}_SCL.png")):
                faltan.append((volcan, fecha))
    return sorted(faltan, key=lambda x: (x[1], x[0]), reverse=True)


def bajar(volcan, fecha, base_dir=SENTINEL_DIR):
    """Escribe <fecha>_SCL.png. False si la copia pública aún no tiene la fecha."""
    import rasterio
    import requests
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.vrt import WarpedVRT

    caja = encuadre(volcan)
    r = requests.post(BUSCADOR, timeout=20, json={
        "collections": ["sentinel-2-l2a"], "bbox": caja, "limit": 50,
        "datetime": f"{fecha}T00:00:00Z/{fecha}T23:59:59Z"})
    r.raise_for_status()
    # Si pasaron dos satélites el mismo día manda el último, igual que en la imagen.
    escenas = sorted(r.json()["features"], key=lambda e: e["properties"]["datetime"], reverse=True)
    if not escenas:
        return False
    lado = max(1, round(VOLCANES[volcan]["buffer_km"] * 2000 / METROS_PIXEL))
    capas = []
    for e in escenas:
        with rasterio.open(e["assets"]["scl"]["href"]) as src, WarpedVRT(
                src, crs="EPSG:4326", transform=from_bounds(*caja, lado, lado),
                width=lado, height=lado, resampling=Resampling.nearest, nodata=0) as vrt:
            capas.append(vrt.read(1))
    scl = componer(capas).astype(np.uint8)
    if not scl.any():
        return False
    Image.fromarray(scl).save(os.path.join(base_dir, volcan, f"{fecha}_SCL.png"), optimize=True)
    return True


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--minutos", type=float, default=10, help="tope de tiempo")
    fin = time.time() + p.parse_args().minutos * 60
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="20",
                      GDAL_HTTP_CONNECTTIMEOUT="10", GDAL_HTTP_MAX_RETRY="2", GDAL_HTTP_RETRY_DELAY="2")

    def una(tarea):
        if time.time() > fin:
            return "sin tiempo"
        try:
            return "bajada" if bajar(*tarea) else "sin producto"
        except Exception as e:
            print(f"  {tarea[0]} {tarea[1]}: {type(e).__name__}: {str(e)[:120]}")
            return "error"

    tareas = pendientes(SENTINEL_DIR, VOLCANES)
    with ThreadPoolExecutor(HILOS) as grupo:
        estados = list(grupo.map(una, tareas))
    print("SCL:", len(tareas), "pendientes;", {e: estados.count(e) for e in sorted(set(estados))})
    if tareas and "bajada" not in estados:
        print("::warning title=Sin SCL nueva::No se bajó ninguna; el análisis usa la regla de color.")


if __name__ == "__main__":
    main()
