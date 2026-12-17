"""
Mide cuanto tarda una imagen en llegar al panel, para comparar antes y despues del cron externo.

Publicacion: primera tesela L2A que toca el recorte del volcan ese dia (catalogo OData, 0 PU).
Panel: primer commit de docs/.s2_last_pub.json cuyo marcador ya cubre esa publicacion. Ese
commit lleva las imagenes, y el panel las lee de raw.githubusercontent, asi que es la hora
real de llegada aunque despues falle el despliegue de Pages.

Uso (requiere `gh` con sesion):
  python scripts/medir_demora.py 2026-11-08 2026-12-17
"""
from __future__ import annotations

import base64
import json
import statistics
import subprocess
import sys
from datetime import datetime, timedelta, timezone

from vigilante_externo import a_fecha, consultar_teselas, get_active_volcanoes, volcanes_en

REPO = "repos/MendozaVolcanic/Copernicus-v1"
MARCADOR = "docs/.s2_last_pub.json"


def gh(ruta: str):
    return json.loads(subprocess.run(["gh", "api", "-X", "GET", ruta], capture_output=True,
                                     text=True, encoding="utf-8", check=True).stdout)


def avances(desde: str) -> list[tuple[datetime, datetime]]:
    """(hora del commit, marcador) en orden."""
    salida, pagina = [], 1
    while True:
        lote = gh(f"{REPO}/commits?path={MARCADOR}&since={desde}T00:00:00Z&per_page=100&page={pagina}")
        for c in lote:
            d = gh(f"{REPO}/contents/{MARCADOR}?ref={c['sha']}")
            marca = json.loads(base64.b64decode(d["content"]))["last_publication"]
            salida.append((a_fecha(c["commit"]["committer"]["date"]), a_fecha(marca)))
        if len(lote) < 100:
            return sorted(salida)
        pagina += 1


def teselas(desde: str, hasta: str) -> list[dict]:
    """De a 3 dias: la consulta trae como maximo 1000 teselas, las mas nuevas."""
    vistas, d, fin = {}, a_fecha(desde + "T00:00:00"), a_fecha(hasta + "T00:00:00")
    while d < fin:
        sig = min(d + timedelta(days=3), fin)
        for p in consultar_teselas(f"{d:%Y-%m-%dT%H:%M:%S}.000Z", hasta_iso=f"{sig:%Y-%m-%dT%H:%M:%S}.000Z"):
            vistas[p["Name"]] = p
        d = sig
    return list(vistas.values())


def resumen(nombre: str, horas: list[float]) -> None:
    h = sorted(horas)
    print(f"{nombre:24s} mediana {statistics.median(h):5.1f} h | p10 {h[len(h) // 10]:5.1f} | "
          f"p90 {h[int(len(h) * .9)]:5.1f} | max {h[-1]:5.1f}")


def main() -> None:
    desde, hasta = sys.argv[1:3]
    volcanes, primera = get_active_volcanoes(), {}
    for p in teselas(desde, hasta):
        paso, pub = a_fecha(p["ContentDate"]["Start"]), a_fecha(p["PublicationDate"])
        for n in volcanes_en(p.get("GeoFootprint"), volcanes):
            k = (n, paso.date())
            if k not in primera or pub < primera[k][1]:
                primera[k] = (paso, pub)
    av, filas, sin_llegar = avances(desde), [], 0
    for paso, pub in primera.values():
        llegada = next((c for c, m in av if m >= pub and c > pub), None)
        if llegada:
            filas.append((paso, pub, llegada))
        else:
            sin_llegar += 1
    print(f"{desde} a {hasta}: {len(filas)} imagenes (volcan y fecha), {sin_llegar} sin llegar aun, "
          f"{len({f[2] for f in filas})} descargas")
    if not filas:
        return
    h = lambda a, b: [(f[b] - f[a]).total_seconds() / 3600 for f in filas]
    resumen("paso a publicacion", h(0, 1))
    resumen("publicacion a panel", h(1, 2))
    resumen("paso a panel (total)", h(0, 2))


if __name__ == "__main__":
    main()
