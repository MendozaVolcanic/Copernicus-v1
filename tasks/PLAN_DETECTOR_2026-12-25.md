# Corrección de la detección de cambios: plan de implementación

> **Para quien ejecute:** usar `executing-plans` y `test-driven-development`, tarea por tarea. Los pasos llevan casilla (`- [ ]`).
> **Estado: aprobado por Nicolás el 2026-12-25. Tareas 1 a 4 programadas, en PR 13, 14 y 15 y en Landsat-v1 PR 3. Tarea 5 sin empezar.**

**Objetivo:** que la nube no se analice como terreno y que un foco visible no se borre ni se publique NORMAL.

**Enfoque:** la nube se lee de la clasificación oficial de cada satélite (SCL en Sentinel-2, QA_PIXEL en Landsat), no del color de una
imagen realzada. El foco se reconoce por física: B12 muy alto junto a B11 bajo, con el núcleo saturado. Los umbrales de cambio no se tocan.

**Herramientas:** Python 3.11, numpy, Pillow, rasterio (nueva, sólo en `change_analysis.yml`), pytest.

**Especificación:** `C:\Users\nmend\OneDrive\Escritorio\claude\Automatizacion web\_auditorias\2026-12-25_copernicus\` (SINTESIS.md,
C_deteccion\INFORME.md, V3\INFORME.md). Hallazgos que cubre: C01, C02 (en lo que toca a focos), C16, C17, V3-01, V3-02, V3-04.

## Restricciones globales
- Cero PU de Copernicus. No lanzar `rerender.yml`, `redescargar_todos_volcanes.yml` ni descargas de Sentinel Hub.
- Las pasadas parciales se publican tal como quedan: la máscara decide qué se **analiza**, nunca qué se publica ni se borra.
- Lógica en rama y pull request, uno por tarea (la 3 y la 4 van juntas). Antes de un push: `git fetch --filter=blob:none origin main`. No usar `git ls-tree -l`.
- No versionar `ESPEC_REVISION_TURNO_OVDAS.md`, `docs/revision_turno.html` ni `centros_nuevos_2026-12-24.jpg`.
- No cambian: Z-score (3,0 y 2,0), Mahalanobis (3,0; 1 % y 3 %), morfológico (40 %), NHI (0,30 y brillo 0,35), SWIR (0,5 %).

## Lo medido el 2026-12-25 (0 PU, con copias públicas)

Setenta escenas S2 que la auditoría clasificó a ojo, 60 % central:

| Máscara | De 40 con 80 % o más de nube, detecta | De 20 con 12 % o menos, falsas sobre 50 % | Correlación con el ojo |
|---|---|---|---|
| La de hoy | 3 | 0 | 0,37 |
| Regla de color sobre los PNG ya publicados | 38 | 1 (Tupungatito 13-dic: 66 %) | 0,97 |
| **SCL, clases 8 y 9** | **38** | **0** | **0,99** |
| SCL, clases 8, 9 y 10 (con cirro) | 39 | 1 (Antillanca 15-dic: 79 %) | 0,97 |

- **SCL no tapa focos.** En las 6 escenas con foco probadas (Villarrica 13, 23, 25, 27 y 28-nov; Nicanor 24-oct) ningún píxel caliente
  quedó en clase nube: salen como nieve (11) u oscuro (2).
- **SCL sí bota focos falsos.** En 6 de 6 escenas con calientes falsos (Antillanca 17 y 20-dic, Guallatiri 21-dic, Llaima 20-dic,
  Tatara-San Pedro 13 y 18-dic) todos los píxeles eran clase 8.
- **Seis cruces entre satélites (S2 del 23-dic, clases 8 y 9):** Antuco, Chaitén y Copahue 100 %, Chillán 98 %, Michinmahuida 90 % y
  Melimoyu 80 % (el resto es cirro, con él llega a 100 %). Melimoyu queda justo en el límite de NUBLADO. En Landsat sólo se pudo confirmar Chillán 20-dic (99 %): la copia pública aún no tenía las del 21-dic.
- **Núcleo saturado:** en 346 escenas, todas las de Villarrica y Chillán con foco tienen B12 en el tope (255). Las falsas llegan como máximo a
  0,98. El margen es chico y la regla se eligió mirando estas mismas escenas: hay que validarla con escenas nuevas.
- **Matiz a V3-02:** el foco inyectado en Mocho sólo da NORMAL en escenas con 92 % o más de nube (13, 17 y 23-dic), donde un foco real no se
  vería. En la despejada del 15-dic el filtro borra 520 de 576 píxeles, pero el estado sigue en ALERTA. El defecto es cierto; su caso fuerte es Villarrica.
- **Los dos casos, con el código de hoy:** Villarrica 23-nov: 254 px calientes, 80 tras el filtro de nieve, 0 estrictos.
  Nicanor 24-oct: 224 calientes, 123 estrictos, ATENCION por NHI, publicado NORMAL por la regla de consistencia.

## Cuota

| Fuente de la SCL | PU al mes | Solicitudes al mes | Observación |
|---|---|---|---|
| **Copia pública en AWS (Element84)** | **0** | **0** | Aparece cerca de 1,2 h después del producto. Recomendada |
| Copernicus, a 20 m nativos | 154 | 591 | Más 143 PU una vez, para llenar el fondo |
| Copernicus, a 800 x 800 | 481 | 591 | Más 457 PU una vez. Descartada: repite píxeles |

Hoy se gastan unas 8.650 PU al mes de 10.000 (estimación por fórmula oficial, 886 imágenes por producto en 45 días).
Landsat no usa cuota de Copernicus: QA_PIXEL viene del mismo servicio gratuito de USGS que ya usa Landsat-v1.

## Revisión especial (lo que más fácil se rompe)
1. **Foco en un claro de una escena casi tapada:** debe avisar, no salir NUBLADO sin más. Prueba en Tarea 3.
2. **Falta la SCL (AWS caído o producto recién salido):** usar la regla de color y decirlo; la corrida no falla. Prueba en Tarea 1.
3. **Sur con pocas escenas despejadas:** el fondo se arma con todas las del archivo de 45 días. Cay tiene sólo 2 utilizables en sus últimas 10 fechas,
   pero 4 en 45 días. Con menos de 3 el estado es SIN_DATOS con motivo, no NORMAL. Prueba en Tarea 1.
4. **Dos teselas o dos pasadas el mismo día:** el mosaico de SCL toma el primer valor distinto de 0. Prueba en Tarea 1.
5. **Pasada parcial:** la zona sin dato (SCL 0) se excluye y no cuenta como nube. Prueba en Tarea 1.

## Archivos
| Archivo | Qué hace |
|---|---|
| Crear `mascara_nube.py` | Única dueña de «esto es nube», para ambos satélites |
| Crear `scripts/bajar_scl.py` | Baja la SCL de AWS para fechas que ya tienen imagen |
| Modificar `change_analysis.py` | Usa la máscara, elige fondo despejado, reconoce focos |
| Modificar `.github/workflows/change_analysis.yml` | Instala `requirements.txt` y rasterio, baja SCL, la versiona |
| Landsat-v1: `landsat_downloader.py` y `config_landsat.py` | Publica `<fecha>_NUBE.png` desde QA_PIXEL |
| Crear `tests/test_detector_casos.py` y `tests/fixtures/detector/` | Casos reales, unos 300 KB. Necesario: la retención borra el 23-nov el 7 de enero |

Imágenes, SCL y scripts de medición guardados en
`C:\Users\nmend\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_f7d86fdc-4584-4e32-8275-9d7332c540d4\detector_2026-12-25`.

---

### Tarea 1: máscara de nube en Sentinel-2

**Interfaces que produce:**
- `mascara_nube.mascara_s2(termica: ndarray, rgb: ndarray | None, scl: ndarray | None) -> tuple[ndarray, ndarray, str]`: nube, sin dato, y fuente
  (`"SCL"`, `"color"` o `"blanco"`). Nube es SCL 8 o 9; sin dato es SCL 0.
- `mascara_nube.leer_scl(carpeta: str, fecha: str, shape: tuple[int, int]) -> ndarray | None`: lee `<fecha>_SCL.png`, vecino más cercano.
- `scripts/bajar_scl.py`: `componer(capas: list[ndarray]) -> ndarray` y `bajar(volcan: str, fecha: str) -> bool`.
- `change_analysis.fechas_de_fondo(volcan: str, sensor: str, fecha_nueva: str, n: int = 10) -> list[str]`: las últimas `n` con nube de 50 % o menos.

- [ ] **Paso 1: pruebas en rojo**

```python
CRUCES = ["Antuco", "Chaiten", "Copahue", "Michinmahuida", "Nevados de Chillan"]

@pytest.mark.parametrize("volcan", CRUCES)
def test_cruce_que_era_nube_sale_nublado(volcan, caso):
    assert caso(volcan, "2026-12-23").analizar("sentinel2")["estado"] == "NUBLADO"

def test_melimoyu_en_el_limite_no_da_confianza_alta(caso):
    r = caso("Melimoyu", "2026-12-23").analizar("sentinel2")
    assert r["nube_pct"] >= 79 and r["confianza"] == "BAJA"

def test_foco_real_no_es_nube(caso):
    c = caso("Villarrica", "2026-11-23")
    nube, _, fuente = mascara_s2(c.termica, c.rgb, c.scl)
    assert fuente == "SCL" and not nube[c.calientes].any() and c.calientes.sum() == 254

def test_sin_scl_usa_color_y_lo_dice(caso):
    c = caso("Antuco", "2026-12-23")
    nube, _, fuente = mascara_s2(c.termica, c.rgb, None)
    assert fuente == "color" and nube.mean() > 0.8

def test_sin_dato_no_cuenta_como_nube():
    nube, vacio, _ = mascara_s2(NEGRA, NEGRA, np.zeros((800, 800), np.uint8))
    assert not nube.any() and vacio.all()

def test_componer_toma_el_primer_valor_valido():
    assert componer([np.array([0, 8]), np.array([4, 4])]).tolist() == [4, 8]

def test_fondo_se_arma_con_escenas_despejadas(volcan_sintetico):
    v = volcan_sintetico(nubes=[0, 100, 0, 100, 0, 100, 0])   # la última es la nueva
    assert len(fechas_de_fondo(v, "sentinel2", v.ultima)) == 3

def test_menos_de_tres_despejadas_es_sin_datos(volcan_sintetico):
    r = analizar_cambio_volcan(volcan_sintetico(nubes=[0, 100, 100, 0, 0]))
    assert r["estado"] == "SIN_DATOS" and "despejadas" in r["detalle"]
```

- [ ] **Paso 2: verlas fallar.** `pytest tests/test_detector_casos.py -v`. Las de módulo nuevo fallan por importación; los cruces, porque hoy los
  seis se publican ATENCION en cada satélite y ALERTA al combinar.
- [ ] **Paso 3: programar.** Regla de color de respaldo: `R>70 y G>70 y B>=G-15` en la térmica y brillo medio `>150` en la RGB. La misma máscara
  se usa en la imagen nueva, el fondo (mediana sólo de píxeles válidos), la línea base, los índices y Mahalanobis. El resultado publica `nube_fuente`.
- [ ] **Paso 4: workflow.** `bajar_scl.py` antes del análisis, con tope de 10 minutos y `continue-on-error`. Los `_SCL.png` van a 20 m nativos, un canal.
- [ ] **Paso 5: pruebas en verde, suite completa y comparación antes y después en las 26 entidades de `C_deteccion\trabajo\ahora`.** Commit y PR.

### Tarea 2: máscara de nube en Landsat
Dos PR: primero Landsat-v1 (publica), después Copernicus-v1 (consume).

**Interfaces:** Landsat-v1 publica `<fecha>_NUBE.png` (0 despejado, 1 nube o nube dilatada, 2 cirro, 255 sin dato).
`mascara_nube.mascara_landsat(nube_png: ndarray | None, shape) -> tuple[ndarray, ndarray, str]`, con fuente `"QA"` o `"ninguna"`.

- [ ] **Paso 1: pruebas en rojo**

```python
def test_qa_a_nube():                       # Landsat-v1. Bits: 0 sin dato, 1 dilatada, 2 cirro, 3 nube
    assert qa_a_nube(np.array([1, 1 << 3, 1 << 1, 1 << 2, 1 << 6])).tolist() == [255, 1, 1, 2, 0]

def test_chillan_landsat_20_dic_sale_nublado(caso):
    assert caso("Nevados de Chillan", "2026-12-20").analizar("landsat")["estado"] == "NUBLADO"

def test_landsat_sin_mascara_no_dice_confianza_alta(caso):
    r = caso("Villarrica", "2026-12-21", sin_mascara=True).analizar("landsat")
    assert r["confianza"] == "BAJA" and r["nube_fuente"] == "ninguna"
```

- [ ] **Paso 2: verlas fallar.** Hoy Landsat publica nube 0 % y confianza ALTA siempre.
- [ ] **Paso 3: programar.** Agregar `"qa": "QA_PIXEL.TIF"` a las bandas L2 y L1. Leer con vecino más cercano: `leer_banda` usa bilineal y mezclaría bits.
- [ ] **Paso 4: confirmar en una corrida real** que USGS entrega QA_PIXEL junto a las otras bandas. **No verificado**: pide credenciales de USGS.
- [ ] **Paso 5: en verde, comparación, commit y PR en cada repo.**

### Tarea 3: el foco sobrevive a la nieve y a la nube
**Por qué:** el filtro de nieve sobra para el calor, porque la nieve absorbe en B12 y nunca supera el brillo 0,35 con NHI sobre 0,30. Y el criterio
estricto compara B12 contra B04, que sobre nieve es altísimo: usar B04 sin recorte tampoco sirve (medido: sigue en 0 píxeles el 23-nov).

**Interfaces que produce:**
- `change_analysis.buscar_foco(termica: ndarray, area_px_m2: float) -> dict | None`: el mayor grupo contiguo de calientes con al menos 200 m2
  saturados (medio píxel nativo). Claves: `area_m2`, `area_saturada_m2`, `fila`, `columna`.
- `change_analysis.area_pixel_png(volcan: str) -> float`: `(buffer_km * 2000 / 800) ** 2`.

- [ ] **Paso 1: pruebas en rojo**

```python
@pytest.mark.parametrize("volcan,fecha,px,m2", [
    ("Villarrica", "2026-11-23", 254, 1588), ("Nevados_de_Chillan_Crater_Nicanor", "2026-10-24", 224, 2016)])
def test_foco_completo(volcan, fecha, px, m2, caso):
    r = caso(volcan, fecha).analizar("sentinel2")
    assert r["nhi_stats"]["n_hot_pixels_nhi"] == px
    assert r["nhi_stats"]["n_hot_pixels_nhi_strict"] > 0
    assert r["foco"]["area_m2"] == pytest.approx(m2, abs=1)

def test_mocho_con_foco_inyectado_sobre_nieve(caso):
    r = caso("Mocho-Choshuenco", "2026-12-15", foco_px=24).analizar("sentinel2")   # escena despejada
    assert r["nhi_stats"]["n_hot_pixels_nhi"] == 576

@pytest.mark.parametrize("volcan,fecha", [("Guallatiri", "2026-12-21"), ("Tatara-San Pedro", "2026-12-13")])
def test_borde_de_nube_no_es_foco(volcan, fecha, caso):
    assert caso(volcan, fecha).analizar("sentinel2")["foco"] is None

def test_foco_en_un_claro_de_escena_tapada(caso):
    r = caso("Villarrica", "2026-11-23", tapar_todo_menos_crater=True).analizar("sentinel2")
    assert r["foco"] is not None and r["estado"] != "NUBLADO" and r["nube_pct"] > 80
```

- [ ] **Paso 2: verlas fallar.** Villarrica da hoy 80 y 0; Mocho da 56 de 576; `foco` no existe.
- [ ] **Paso 3: programar.** Quitar `mascara_no_nieve` de `calcular_nhi` y `calcular_vrp_estimado` (deja de aplicarse, `ndsi_aplicado` pasa a `False`).
  Un píxel caliente es estricto si cumple la razón actual **o** si su B12 está en 255. El foco se busca antes de la salida NUBLADO.
- [ ] **Paso 4: en verde, comparación y commit.** Va en el mismo PR que la Tarea 4: sola, el foco volvería a caer en NORMAL. Efecto esperado: la potencia estimada del Villarrica 23-nov pasa de 12 a 62 MW.

### Tarea 4: un foco nunca se publica NORMAL
**Interfaces:** `change_analysis.aplicar_consistencia(estado: str, detalle: str, consistente: bool, foco: dict | None) -> tuple[str, str]`

- [ ] **Paso 1: pruebas en rojo**

```python
FOCO = {"area_m2": 1588, "area_saturada_m2": 400, "fila": 396, "columna": 394}

@pytest.mark.parametrize("estado,consistente,foco,esperado", [
    ("ATENCION", False, FOCO, "ATENCION"),   # hoy: NORMAL
    ("ALERTA", False, FOCO, "ATENCION"),     # primera vez: queda pendiente de confirmar
    ("ATENCION", False, None, "NORMAL"),     # sin foco, la regla sigue igual
    ("ALERTA", True, FOCO, "ALERTA")])
def test_consistencia(estado, consistente, foco, esperado):
    assert aplicar_consistencia(estado, "x", consistente, foco)[0] == esperado

def test_titular_combinado_nombra_el_foco_y_su_fecha(caso):
    r = caso("Villarrica", "2026-11-23").combinado()
    assert r["estado"] != "NORMAL" and "2026-11-23" in r["detalle"] and "foco" in r["detalle"].lower()
```

- [ ] **Paso 2: verlas fallar** (`change_analysis.py:1226` a `1232` baja ATENCION a NORMAL).
- [ ] **Paso 3: programar.** Si algún satélite tiene foco, el titular combinado empieza por él, con satélite, fecha y área.
- [ ] **Paso 4: en verde, comparación, commit y PR.**

### Tarea 5: umbrales y Mahalanobis (sólo con decisión del dueño)
No se programa. Tras una semana con las tareas 1 a 4 publicadas, se entrega una tabla con cuántos estados decide cada método ya sin nube, y con ella
se decide: si Mahalanobis deja de elevar el estado (C05), si una misma imagen puede confirmarse a sí misma (C03), si «Anomalía SWIR» exige foco (C15),
y los umbrales en metros cuadrados (C07). Hacerlo antes ajustaría el detector a la nube.

## Riesgos
| Riesgo | Qué se verá | Cómo se controla |
|---|---|---|
| Más NUBLADO y SIN_DATOS en el sur | Menos volcanes con estado, sobre todo en la Austral | Es lo honesto. Se informa el conteo antes y después en cada PR |
| La SCL confunde nieve, ceniza o penacho con nube | Un cambio real queda excluido | El foco saturado se busca sin máscara. Validar en invierno: la muestra es de noviembre y diciembre |
| Fumarola tibia que no satura B12 | No cuenta como foco protegido | Sigue por el NHI y la regla actuales. No empeora |
| Terreno muy claro que sature B12 | Foco falso | Ninguno en 346 escenas, pero el margen es 0,98 contra 1,00. Revisar cada foco nuevo la primera semana |
| La copia de AWS cambia o se cae | Fuente «color» en vez de «SCL» | Respaldo automático y visible. Copernicus queda como alternativa por 154 PU al mes |
| Historial con estados antiguos | Rachas heredadas de nube, unos 10 registros | No se borra. Se anota la fecha del cambio en `STATUS.md` |

## Foco en Landsat (agregado al ver las primeras máscaras)
La QA de Landsat marca como nube focos que se ven a través de nube delgada: Nevados de Chillán 18-nov y 4-dic. Sin protección, la máscara los
borraba. Se busca el mismo núcleo saturado en SWIR, con al menos 450 m2 (medio píxel nativo). En 110 escenas de 25 volcanes dio sólo
Villarrica 11, 26 y 27-nov, en el cráter. El foco falso del Villarrica 21-dic no satura y no pasa.

## Focos falsos en bordes (2026-12-28)
La primera semana publicó focos falsos. Repasado todo el archivo de 45 días (1.423 escenas, los dos satélites), la regla daba 42 focos y 9 eran falsos:
- 8 bordes de nube en Sentinel-2: Isluga 26-dic, Mocho-Choshuenco 18-dic, Puyehue 23-nov y 20-dic, Longaví 23-nov, Carrán 23-nov, Descabezado
  Grande 18-dic y Laguna del Maule 20-nov. Causa probable, no demostrada: desfase entre bandas donde se unen dos detectores.
- 1 borde de pasada en Landsat: Parinacota 26-dic, un píxel con SWIR2 al tope y SWIR1 en cero (banda sin dato).

**Regla nueva:** se descarta el grupo que toca nube (a 100 m o menos) y queda entero a más de 500 m del centro, y no cuenta el píxel con SWIR1 en cero.
Los 33 focos reales, de Villarrica y Nevados de Chillán, se conservan con la misma área.
- No basta la nube: el foco del Nicanor del 30-nov está 100 % clasificado como nube.
- No basta la distancia: el de Chillán del 27-nov está en el flanco, a unos 900 m, y es real.
- **Límite conocido:** un foco real nuevo, lejos del centro y pegado a nube, no se protege en esa escena. Se verá en la siguiente despejada.
- Los 500 y 100 m se eligieron mirando estas escenas: hay que validarlos con las que vengan.

## Orden y vuelta atrás
Tareas 1 y luego 3 con 4 en Copernicus-v1; la 2 puede ir en paralelo en Landsat-v1. Cada PR se revierte solo. Nada borra imágenes.

## Resultado medido (26 entidades, imágenes del 25-dic)
| | ALERTA | ATENCION | NORMAL | NUBLADO |
|---|---|---|---|---|
| Combinado, antes | 16 | 5 | 3 | 2 |
| Combinado, después | 9 | 13 | 0 | 4 |
| Sentinel-2, antes | 10 | 4 | 8 | 4 |
| Sentinel-2, después | 5 | 2 | 0 | 19 |

- Landsat se midió todavía sin su máscara: es lo que sostiene casi todas las ATENCION.
- 21 de 282 escenas antiguas quedaron sin SCL por cortes de red; ninguna es la última de su volcán.
- Sin nube en el fondo, Mahalanobis queda más sensible en el norte despejado: Irruputuncu sube de ATENCION a ALERTA y el cráter de Láscar de
  NORMAL a ATENCION, sin cambio volcánico conocido. Decide 4 de las 5 ALERTA Sentinel-2. Es la primera decisión de la Tarea 5.
