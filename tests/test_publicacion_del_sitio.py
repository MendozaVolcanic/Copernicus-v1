"""El sitio se vuelve a publicar cuando un robot cambia un dato que sirve Pages.

Un push hecho con GITHUB_TOKEN no dispara workflows: el 2026-12-29 el análisis subió su
resultado y la página de Cambios siguió mostrando el del día anterior.
"""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
FLUJOS = Path(__file__).parent.parent / ".github" / "workflows"


def _leer(nombre):
    return yaml.safe_load((FLUJOS / nombre).read_text(encoding="utf-8"))


DEPLOY = _leer("deploy.yml")


@pytest.mark.parametrize("flujo", ["change_analysis.yml", "retencion_diaria.yml"])
def test_publica_despues_de_los_flujos_que_cambian_datos_del_sitio(flujo):
    # Por nombre exacto: si alguien renombra el flujo, el disparo muere en silencio.
    disparo = DEPLOY[True]["workflow_run"]          # YAML 1.1 lee la clave `on` como True
    assert _leer(flujo)["name"] in disparo["workflows"]
    assert disparo["types"] == ["completed"]


def test_sigue_publicando_con_cada_cambio_en_main():
    assert DEPLOY[True]["push"]["branches"] == ["main"]


def test_un_flujo_fallido_no_publica_ni_cancela_una_publicacion_en_curso():
    trabajo = DEPLOY["jobs"]["deploy"]
    assert "workflow_run.conclusion == 'success'" in trabajo["if"]
    # A nivel de workflow, la fila se aplica antes de mirar el `if`.
    assert "concurrency" not in DEPLOY and trabajo["concurrency"]["group"] == "pages-deploy"


def test_publica_lo_ultimo_de_main():
    paso = next(p for p in DEPLOY["jobs"]["deploy"]["steps"] if "checkout" in p.get("uses", ""))
    assert paso["with"]["ref"] == "main"
