"""
Vigilante externo: decide si hay que lanzar la descarga, sin gastar cuota (0 PU).

POR QUE EXISTE
GitHub ejecuta unas 2 corridas al dia del `schedule` de copernicus.yml en vez de una
cada 15 minutos, y a horas corridas. Una imagen publicada puede esperar 14 h. Este script
corre en vigilante.yml, que dispara un reloj externo (cron-job.org), y solo lanza
copernicus.yml cuando se cumplen las cuatro condiciones:

  1. Nadie esta usando el grupo `push-main`. GitHub guarda una sola corrida pendiente por
     grupo: encolar otra CANCELA la que esperaba (analisis de cambios, retencion, etc.).
  2. La descarga no fallo hace poco. Sin esta espera, una cuota agotada se reintentaria
     cada 15 minutos.
  3. Hay una tesela nueva que toca el recorte de algun volcan. La consulta cubre Chile
     entero y cerca del 93 % de lo que devuelve no toca ninguno.
  4. La ultima tesela util lleva CALMA_MIN publicada. Las teselas de un mismo paso salen
     con hasta 27 min de diferencia (medido 8-nov a 16-dic-2026) y el descargador no vuelve
     a bajar una fecha que ya tiene: llegar antes congelaria una imagen cortada.

El marcador docs/.s2_last_pub.json NO se toca aca: lo avanza copernicus.yml tras descargar.
Si este script decide esperar, el disparo siguiente vuelve a mirar lo mismo.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "scripts")]

from config_sentinel2 import BUFFER_KM, get_active_volcanoes  # noqa: E402
from watcher_odata import CHILE_WKT, ODATA_URL, leer_marcador  # noqa: E402

CALMA_MIN = 30
ESPERA_TRAS_FALLO_MIN = 120
MARCADOR_VIEJO_H = 48
FLUJO_DESCARGA = "copernicus.yml"
MODO_LIVIANO = "solo_si_hay_nuevas"
ESTADOS_ACTIVOS = ("in_progress", "queued", "pending", "waiting", "requested")


def a_fecha(iso: str) -> datetime:
    return datetime.fromisoformat(iso[:19]).replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- geometria
def puntos_recorte(lat: float, lon: float, buffer_km: float) -> list[tuple[float, float]]:
    """Centro, bordes y esquinas del recorte de un volcan (lon, lat)."""
    dy = buffer_km / 111.0
    dx = dy / math.cos(math.radians(lat))
    return [(lon + i * dx, lat + j * dy) for i in (-1, 0, 1) for j in (-1, 0, 1)]


def dentro(x: float, y: float, anillo: list) -> bool:
    adentro = False
    for (x1, y1), (x2, y2) in zip(anillo, anillo[1:] + anillo[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            adentro = not adentro
    return adentro


def volcanes_en(huella: dict | None, volcanes: dict) -> list[str]:
    """Volcanes cuyo recorte toca la huella. Sin huella se asumen todos: ante la duda, bajar."""
    if not huella or huella.get("type") not in ("Polygon", "MultiPolygon"):
        return list(volcanes)
    c = huella["coordinates"]
    anillos = [c[0]] if huella["type"] == "Polygon" else [p[0] for p in c]
    return [
        n for n, v in volcanes.items()
        if any(dentro(x, y, a) for a in anillos
               for x, y in puntos_recorte(v["lat"], v["lon"], v.get("buffer_km", BUFFER_KM)))
    ]


# ---------------------------------------------------------------- decision
def decidir(ahora: datetime, ocupado: list[str], ultimo_fallo: datetime | None,
            publicaciones: list[datetime]) -> tuple[bool, str]:
    """publicaciones: las de teselas utiles posteriores al marcador."""
    if ocupado:
        return False, "grupo push-main ocupado por " + ", ".join(ocupado)
    if ultimo_fallo and ahora - ultimo_fallo < timedelta(minutes=ESPERA_TRAS_FALLO_MIN):
        return False, f"la descarga fallo a las {ultimo_fallo:%H:%M} UTC, se espera {ESPERA_TRAS_FALLO_MIN} min"
    if not publicaciones:
        return False, "sin teselas nuevas sobre los volcanes"
    calma = (ahora - max(publicaciones)).total_seconds() / 60
    if calma < CALMA_MIN:
        return False, f"publicacion en curso (ultima hace {calma:.0f} min, se esperan {CALMA_MIN})"
    return True, f"{len(publicaciones)} teselas nuevas sobre los volcanes"


# ---------------------------------------------------------------- red
def consultar_teselas(desde_iso: str, hasta_iso: str | None = None, intentos: int = 3) -> list[dict]:
    filtro = (
        "Collection/Name eq 'SENTINEL-2' and contains(Name,'MSIL2A') "
        f"and PublicationDate gt {desde_iso} "
        f"and OData.CSC.Intersects(area=geography'SRID=4326;{CHILE_WKT}')"
    )
    if hasta_iso:
        filtro += f" and PublicationDate le {hasta_iso}"
    # $top alto: en el peak salen ~200 teselas por hora y las que no tocan volcanes
    # no avanzan el marcador, asi que se acumulan.
    url = ODATA_URL + "?" + urllib.parse.urlencode(
        {"$filter": filtro, "$orderby": "PublicationDate desc", "$top": "1000"})
    for i in range(intentos):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)["value"]
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(5 * (i + 1))
    return []


def github(ruta: str, cuerpo: dict | None = None) -> dict:
    req = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/{ruta}",
        data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
        headers={"Accept": "application/vnd.github+json",
                 "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r:
        datos = r.read()
    return json.loads(datos) if datos else {}


def flujos_push_main(carpeta: Path = RAIZ / ".github" / "workflows") -> set[str]:
    """Flujos del grupo push-main, leidos de los .yml para no mantener una lista aparte."""
    return {p.name for p in carpeta.glob("*.yml")
            if re.search(r"^\s*group:\s*push-main\s*$", p.read_text(encoding="utf-8"), re.M)}


def corridas_ocupando() -> list[str]:
    grupo, ocupado = flujos_push_main(), set()
    for estado in ESTADOS_ACTIVOS:
        for r in github(f"runs?status={estado}&per_page=100")["workflow_runs"]:
            archivo = r["path"].split("@")[0].rsplit("/", 1)[-1]
            if archivo in grupo:
                ocupado.add(archivo)
    return sorted(ocupado)


def ultimo_fallo_descarga() -> datetime | None:
    """Hora del fallo si la ULTIMA descarga terminada fallo; None si termino bien."""
    for r in github(f"workflows/{FLUJO_DESCARGA}/runs?status=completed&per_page=10")["workflow_runs"]:
        if r["conclusion"] in ("failure", "timed_out"):
            return a_fecha(r["updated_at"])
        if r["conclusion"] == "success":
            return None
    return None


def main() -> int:
    ahora = datetime.now(timezone.utc)
    marcador = leer_marcador()
    print(f"[vigilante] Marcador: {marcador}")

    ocupado, fallo = corridas_ocupando(), ultimo_fallo_descarga()
    try:
        productos = consultar_teselas(marcador)
    except Exception as e:
        # Un tropiezo de Copernicus no es motivo de alarma: el disparo siguiente reintenta.
        # Pero si ademas el panel lleva dos dias sin avanzar, tiene que verse en rojo.
        viejo = ahora - a_fecha(marcador) > timedelta(hours=MARCADOR_VIEJO_H)
        print(f"::{'error' if viejo else 'warning'}::Catalogo de Copernicus sin respuesta: {type(e).__name__}: {e}")
        return 1 if viejo else 0

    volcanes = get_active_volcanoes()
    utiles = [a_fecha(p["PublicationDate"]) for p in productos if volcanes_en(p.get("GeoFootprint"), volcanes)]
    print(f"[vigilante] {len(productos)} teselas nuevas en Chile, {len(utiles)} tocan volcanes")

    lanzar, motivo = decidir(ahora, ocupado, fallo, utiles)
    print(f"::notice::{'LANZA descarga' if lanzar else 'No lanza'}: {motivo}")
    if lanzar and os.environ.get("SOLO_PROBAR") != "true":
        github(f"workflows/{FLUJO_DESCARGA}/dispatches",
               {"ref": os.environ.get("RAMA", "main"), "inputs": {"modo": MODO_LIVIANO}})
        print("[vigilante] Descarga lanzada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
