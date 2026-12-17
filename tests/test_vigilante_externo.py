"""Vigilante externo: cuando lanza la descarga, cuando espera, y que el disparo manual siga igual."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import vigilante_externo as v  # noqa: E402

AHORA = datetime(2026, 12, 16, 19, 0, tzinfo=timezone.utc)
FLUJOS = RAIZ / ".github" / "workflows"


def hace(minutos):
    return AHORA - timedelta(minutes=minutos)


@pytest.mark.parametrize("ocupado,fallo,pubs,lanza,texto", [
    ([], None, [hace(45), hace(31)], True, "2 teselas"),
    ([], None, [], False, "sin teselas"),
    ([], None, [hace(90), hace(10)], False, "en curso"),
    (["retencion_diaria.yml"], None, [hace(60)], False, "ocupado"),
    ([], hace(30), [hace(60)], False, "fallo"),
    ([], hace(130), [hace(60)], True, "1 teselas"),
])
def test_decidir(ocupado, fallo, pubs, lanza, texto):
    ok, motivo = v.decidir(AHORA, ocupado, fallo, pubs)
    assert ok is lanza and texto in motivo


def cuadro(x0, y0, x1, y1):
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


def test_huella_toca_solo_lo_que_corresponde():
    volc = {"A": {"lat": -39.42, "lon": -71.93, "buffer_km": 3},
            "B": {"lat": -23.37, "lon": -67.73, "buffer_km": 3}}
    assert v.volcanes_en(cuadro(-72.5, -40, -71.5, -39), volc) == ["A"]
    assert v.volcanes_en(cuadro(-75, -30, -74, -29), volc) == []
    # borde de tesela que corta el recorte sin contener el centro: igual cuenta
    assert v.volcanes_en(cuadro(-71.92, -40, -71, -39), volc) == ["A"]
    multi = {"type": "MultiPolygon", "coordinates": [cuadro(-75, -30, -74, -29)["coordinates"],
                                                      cuadro(-68, -24, -67, -23)["coordinates"]]}
    assert v.volcanes_en(multi, volc) == ["B"]
    assert v.volcanes_en(None, volc) == ["A", "B"]


def test_grupo_push_main_se_lee_de_los_flujos():
    grupo = v.flujos_push_main(FLUJOS)
    assert {"copernicus.yml", "change_analysis.yml", "retencion_diaria.yml", "spectral_indices.yml"} <= grupo
    assert "vigilante.yml" not in grupo, "en push-main cancelaria corridas pendientes"


def test_ocupado_ignora_flujos_fuera_del_grupo(monkeypatch):
    def falso(ruta, cuerpo=None):
        if "status=queued" in ruta:
            return {"workflow_runs": [{"path": ".github/workflows/retencion_diaria.yml"},
                                      {"path": ".github/workflows/vigilante.yml"},
                                      {"path": "dynamic/pages/pages-build-deployment"}]}
        return {"workflow_runs": []}
    monkeypatch.setattr(v, "github", falso)
    assert v.corridas_ocupando() == ["retencion_diaria.yml"]


@pytest.mark.parametrize("conclusiones,hay_fallo", [
    (["success", "failure"], False), (["failure", "success"], True),
    (["cancelled", "timed_out"], True), ([], False)])
def test_ultimo_fallo(monkeypatch, conclusiones, hay_fallo):
    runs = [{"conclusion": c, "updated_at": "2026-12-16T18:00:00Z"} for c in conclusiones]
    monkeypatch.setattr(v, "github", lambda *a, **k: {"workflow_runs": runs})
    assert (v.ultimo_fallo_descarga() is not None) is hay_fallo


def preparar(monkeypatch, pub_min, solo_probar=None, marcador_h=5):
    llamadas, ahora = [], datetime.now(timezone.utc)
    f = lambda d: d.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    monkeypatch.setattr(v, "leer_marcador", lambda: f(ahora - timedelta(hours=marcador_h)))
    monkeypatch.setattr(v, "corridas_ocupando", lambda: [])
    monkeypatch.setattr(v, "ultimo_fallo_descarga", lambda: None)
    monkeypatch.setattr(v, "consultar_teselas", lambda m: [
        {"PublicationDate": f(ahora - timedelta(minutes=pub_min)), "GeoFootprint": None}])
    monkeypatch.setattr(v, "github", lambda ruta, cuerpo=None: llamadas.append((ruta, cuerpo)) or {})
    monkeypatch.delenv("SOLO_PROBAR", raising=False)
    monkeypatch.setenv("RAMA", "main")
    if solo_probar:
        monkeypatch.setenv("SOLO_PROBAR", solo_probar)
    return llamadas


def test_lanza_siempre_en_modo_liviano(monkeypatch):
    llamadas = preparar(monkeypatch, 60)
    assert v.main() == 0
    assert llamadas == [("workflows/copernicus.yml/dispatches",
                         {"ref": "main", "inputs": {"modo": "solo_si_hay_nuevas"}})]


def test_no_lanza_en_prueba_ni_con_publicacion_en_curso(monkeypatch):
    assert preparar(monkeypatch, 60, solo_probar="true") == [] and v.main() == 0
    llamadas = preparar(monkeypatch, 5)
    v.main()
    assert llamadas == []


@pytest.mark.parametrize("marcador_h,codigo", [(5, 0), (72, 1)])
def test_catalogo_caido_solo_es_rojo_si_el_panel_no_avanza(monkeypatch, marcador_h, codigo):
    llamadas = preparar(monkeypatch, 60, marcador_h=marcador_h)
    monkeypatch.setattr(v, "consultar_teselas", lambda m: (_ for _ in ()).throw(OSError("caido")))
    assert v.main() == codigo and llamadas == []


def test_contrato_de_los_flujos():
    yaml = pytest.importorskip("yaml")
    cop = yaml.safe_load((FLUJOS / "copernicus.yml").read_text(encoding="utf-8"))
    on = cop[True]  # YAML 1.1 lee la clave `on` como True
    modo = on["workflow_dispatch"]["inputs"]["modo"]
    assert modo["default"] == "completo" and v.MODO_LIVIANO in modo["options"]
    assert len(on["schedule"]) == 2, "el schedule de GitHub queda como respaldo"
    vig = yaml.safe_load((FLUJOS / "vigilante.yml").read_text(encoding="utf-8"))
    assert vig["permissions"] == {"contents": "read", "actions": "write"}
    assert "secrets." not in (FLUJOS / "vigilante.yml").read_text(encoding="utf-8")


@pytest.mark.parametrize("evento,modo,forzado", [
    ("workflow_dispatch", "completo", True), ("workflow_dispatch", "", True),
    ("workflow_dispatch", "solo_si_hay_nuevas", False), ("schedule", "", False)])
def test_paso_detectar_ejecutado(tmp_path, evento, modo, forzado):
    """Corre el bash real del paso 'detectar' con un python de mentira."""
    import os, shutil, subprocess
    yaml = pytest.importorskip("yaml")
    bash = shutil.which("bash")
    if os.name == "nt":  # el bash de System32 es WSL
        bash = r"C:\Program Files\Git\bin\bash.exe"
    if not bash or not os.path.exists(bash):
        pytest.skip("sin bash")
    cop = yaml.safe_load((FLUJOS / "copernicus.yml").read_text(encoding="utf-8"))
    paso = next(s for s in cop["jobs"]["detectar"]["steps"] if s.get("id") == "watch")
    guion = "python() { echo VIGILANTE; }\n" + paso["run"].replace("${{ github.event_name }}", evento)
    salida = subprocess.run([bash, "-ec", guion], capture_output=True, text=True, check=True,
                            env={**os.environ, "MODO": modo, "GITHUB_OUTPUT": "salida.txt"}, cwd=tmp_path)
    assert ("VIGILANTE" not in salida.stdout) is forzado
    assert (tmp_path / "salida.txt").exists() is forzado
