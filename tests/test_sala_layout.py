"""La Sala es una pantalla desatendida: las bandas de aviso no pueden quitarle
la fila flexible a las imagenes.

Que prueba: que cada bloque del body tiene su fila fija y que la flexible es la
de <main>. No mide pixeles: eso se comprobo en navegador (1080x1920) el 2026-12-25.
"""
import re
from pathlib import Path

HTML = (Path(__file__).parent.parent / "docs" / "sala_monitoreo.html").read_text(encoding="utf-8")


def test_la_fila_flexible_es_la_de_las_imagenes():
    # la regla de "body {" que define filas, no la de "html, body"
    filas = re.search(r"\n  body \{.*?grid-template-rows: ([^;]+);", HTML, re.S).group(1)
    pistas = re.findall(r"minmax\([^)]*\)|\S+", filas)
    asignadas = dict(re.findall(r"body > ([.\w-]+) \{ grid-row: (\d+); \}", HTML))
    assert set(asignadas) == {"nav", ".estado-global", ".aviso-nueva", "main", "footer"}
    assert len(set(asignadas.values())) == len(pistas) == 5
    flexibles = [i for i, p in enumerate(pistas, 1) if "fr" in p]
    assert flexibles == [int(asignadas["main"])]
