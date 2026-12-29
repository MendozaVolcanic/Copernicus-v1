"""Una subida que falla tiene que dejar el workflow en rojo.

Corre el paso real de cada workflow contra un remoto local, sin red. Antes terminaban
en `git push || true`: el panel podía quedar viejo con todos los runs en verde.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
RAIZ = Path(__file__).parent.parent
FLUJOS = {                      # workflow: archivo que ese paso versiona
    "change_analysis": "docs/change_detection/change_results.json",
    "spectral_indices": "docs/sentinel2/Prueba/2026-12-28_NDVI.png",
    "rerender": "docs/sentinel2/Prueba/2026-12-28_RGB.png",
}
INDICES = ("NDVI", "NBR", "SWIR_Anomaly")


def _bash():
    ruta = r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else shutil.which("bash")   # el de System32 es WSL
    return ruta if ruta and os.path.exists(ruta) else None


BASH = _bash()
pytestmark = pytest.mark.skipif(not BASH, reason="sin bash")


def git(carpeta, *args):
    return subprocess.run(["git", "-C", str(carpeta), *args], check=True, capture_output=True, encoding="utf-8").stdout.strip()


def paso_que_sube(flujo):
    datos = yaml.safe_load((RAIZ / ".github" / "workflows" / f"{flujo}.yml").read_text(encoding="utf-8"))
    pasos = [p["run"] for t in datos["jobs"].values() for p in t["steps"] if "git commit" in p.get("run", "")]
    assert len(pasos) == 1
    return pasos[0]


@pytest.fixture
def repo(tmp_path):
    """Remoto pelado y un clon con el script de subida, como en el runner."""
    remoto, clon = tmp_path / "remoto.git", tmp_path / "clon"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
    subprocess.run(["git", "clone", "-q", str(remoto), str(clon)], check=True, capture_output=True)
    git(clon, "config", "user.name", "prueba")
    git(clon, "config", "user.email", "prueba@local")
    git(clon, "checkout", "-q", "-B", "main")
    (clon / "scripts").mkdir()
    script = RAIZ / "scripts" / "subir_a_main.sh"
    if script.exists():
        (clon / "scripts" / script.name).write_bytes(script.read_bytes().replace(b"\r\n", b"\n"))
    for archivo in [*FLUJOS.values(), "docs/change_detection/change_history.json",
                    *(f"docs/sentinel2/Prueba/2026-12-01_{i}.png" for i in INDICES)]:
        (clon / archivo).parent.mkdir(parents=True, exist_ok=True)
        (clon / archivo).write_text("viejo")
    git(clon, "add", ".")
    git(clon, "commit", "-q", "-m", "base")
    git(clon, "push", "-q", "origin", "main")
    return remoto, clon


def rechazar(remoto, veces):
    """El remoto rechaza los primeros `veces` intentos."""
    gancho = remoto / "hooks" / "pre-receive"
    gancho.write_bytes(f"#!/bin/sh\necho x >> intentos\n[ $(wc -l < intentos) -gt {veces} ]\n".encode())
    gancho.chmod(0o755)


def intentos(remoto):
    return len((remoto / "intentos").read_text().split())


def correr(clon, flujo):
    (clon / FLUJOS[flujo]).write_text("nuevo")
    env = {**os.environ, "ESPERA_SUBIDA": "0", "VOLCANES": "Prueba", "TIPOS": "RGB", "DIAS": "1"}
    return subprocess.run([BASH, "-e", "-o", "pipefail", "-c", paso_que_sube(flujo).replace("\r\n", "\n")],
                          cwd=clon, env=env, capture_output=True, encoding="utf-8", timeout=120)


@pytest.mark.parametrize("flujo", FLUJOS)
def test_sube_lo_nuevo(repo, flujo):
    remoto, clon = repo
    r = correr(clon, flujo)
    assert r.returncode == 0, r.stderr
    assert git(remoto, "show", f"main:{FLUJOS[flujo]}") == "nuevo"


@pytest.mark.parametrize("flujo", FLUJOS)
def test_subida_rechazada_termina_en_rojo(repo, flujo):
    remoto, clon = repo
    rechazar(remoto, 99)
    r = correr(clon, flujo)
    assert r.returncode != 0
    assert intentos(remoto) == 5


@pytest.mark.parametrize("flujo", FLUJOS)
def test_reintenta_hasta_que_pasa(repo, flujo):
    remoto, clon = repo
    rechazar(remoto, 2)
    assert correr(clon, flujo).returncode == 0
    assert intentos(remoto) == 3 and git(remoto, "show", f"main:{FLUJOS[flujo]}") == "nuevo"


@pytest.mark.parametrize("flujo", FLUJOS)
def test_conserva_lo_que_otro_subio_entre_medio(repo, tmp_path, flujo):
    remoto, clon = repo
    otro = tmp_path / "otro"
    subprocess.run(["git", "clone", "-q", str(remoto), str(otro)], check=True, capture_output=True)
    git(otro, "config", "user.name", "otro")
    git(otro, "config", "user.email", "otro@local")
    (otro / "ajeno.txt").write_text("ajeno")
    git(otro, "add", ".")
    git(otro, "commit", "-q", "-m", "ajeno")
    git(otro, "push", "-q", "origin", "main")
    r = correr(clon, flujo)
    assert r.returncode == 0, r.stderr
    assert git(remoto, "show", "main:ajeno.txt") == "ajeno"
    assert git(remoto, "show", f"main:{FLUJOS[flujo]}") == "nuevo"


def test_analisis_sin_resultado_nuevo_termina_en_rojo(repo):
    """El resultado lleva la hora de la corrida: si no cambió, el análisis no escribió nada."""
    _, clon = repo
    r = subprocess.run([BASH, "-e", "-c", paso_que_sube("change_analysis").replace("\r\n", "\n")],
                       cwd=clon, capture_output=True, encoding="utf-8", timeout=60)
    assert r.returncode != 0


def test_las_pruebas_corren_en_cada_pull_request_sin_claves():
    ruta = RAIZ / ".github" / "workflows" / "pruebas.yml"
    flujo = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    assert "pull_request" in flujo[True]          # YAML 1.1 lee la clave `on` como True
    assert flujo["permissions"] == {"contents": "read"}
    assert "secrets." not in ruta.read_text(encoding="utf-8")
    assert "push-main" not in flujo["concurrency"]["group"]


@pytest.mark.parametrize("ruta", [r for r in sorted((RAIZ / ".github" / "workflows").glob("*.yml"))
                                  if "group: push-main" in r.read_text(encoding="utf-8")], ids=lambda r: r.stem)
def test_en_la_fila_de_subida_nadie_cancela_al_que_espera(ruta):
    """El 2026-12-29 la retención canceló al análisis: sin `queue: max` sólo espera una corrida por grupo."""
    fila = yaml.safe_load(ruta.read_text(encoding="utf-8"))["concurrency"]
    assert fila == {"group": "push-main", "cancel-in-progress": False, "queue": "max"}
