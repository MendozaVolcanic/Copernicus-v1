# Copernicus-v1 — Instrucciones del proyecto

Monitoreo satelital Sentinel-2 + Landsat 8/9 para **51 entidades** (43 volcanes chilenos + 8 vistas zoom).
Dashboard: https://mendozavolcanic.github.io/Copernicus-v1/
Traspaso: `STATUS.md` (bloque 0).

## Arquitectura general

```
Copernicus-v1/
├── docs/
│   ├── index.html                          Dashboard principal (modos individual/multi/zona/personal/riesgosos/Landsat)
│   ├── ayuda.html                          Manual con sensores, bandas, frecuencias
│   ├── proximas_pasadas.html               Visor predicción S2 (countdown vivo)
│   ├── proximas_pasadas.json               Regenerado 2×día por cron
│   ├── gif_builder.html                    Constructor GIF interactivo client-side
│   ├── change_detection.html               Estado actual + history
│   ├── fechas_disponibles_copernicus.json  Índice global de fechas
│   ├── experimental/cog_viewer.html        Leaflet + Microsoft Planetary Computer
│   ├── change_detection/*.json             Resultados V2 multi-sensor
│   ├── lib/gif.js + gif.worker.js          Generación GIF browser
│   ├── plantillas/Cambios_morfologicos.pptx  Plantilla institucional 16:9 con lámina molde. No editar a mano: scripts/armar_plantilla_ppt.py
│   ├── sentinel2/<volcan>/                 Imágenes + metadata + reportes
│   └── timelapses/                         GIFs dashboard últimos 30 días
│
├── bibliografia/                            Estudio exhaustivo (~149 refs, 15 PDFs)
│   ├── BIBLIOGRAFIA.md                     Índice maestro
│   └── IMPLEMENTACION.md                   Roadmap accionable con pseudocódigo
│
├── sentinel2_downloader.py                 Descarga L2A + fail-fast 401 + dedup misma fecha
├── change_analysis.py                      Detección V2 multi-sensor
├── timelapse_generator.py / *_auto.py      GIFs PPT y dashboard
├── gif_optimizer.py                        MAXCOVERAGE para thermal (preserva anomalías)
├── ppt_generator.py                        PPT con orden RGB/Thermal correcto
├── generar_proximas_pasadas.py             Predicción JSON
├── spectral_downloader.py                  NDVI/NBR
├── config_sentinel2.py                     51 entidades (43 + 8 zoom)
└── .github/workflows/                      Cron 2×día + análisis cambios 22:30 UTC
```

## Modos del dashboard

1. **Vista Individual** — 1 volcán × 1 fecha, RGB + Thermal con selector calendario
2. **Multi-Volcán por Zona** — toda una zona en grid (Norte/Centro/Sur/Austral)
3. **Monitoreo Personal** — checkboxes multi-zona (violeta `#a371f7`)
4. **14 más Riesgosos** — ranking SERNAGEOMIN (naranja `#f97316`)
5. **Landsat 8/9** — ⚠️ **ya no es un modo de este dashboard**: es un enlace externo al
   dashboard hermano (`docs/index.html:806`). `VOLCANES_LANDSAT_ZONAS` no existe en el
   HTML servido. Desde el 30-ago el enlace lleva `?volcan=<el actual>`, así que el
   contexto ya no se pierde al cruzar. Los tres composites Landsat (RGB, SWIR, THERMAL)
   viven en Landsat-v1.
6. **Visores extra:** Change Detection, COG Viewer, Próximas Pasadas, Constructor GIF, Manual de Ayuda

## Reglas de edición (CRÍTICAS)

- **NO usar innerHTML con contenido dinámico** → hook de seguridad lo bloquea. Usar `createElement` + `textContent`.
- **Landsat data vive en repo externo** `Landsat-v1` (raw.githubusercontent.com). No duplicar imágenes acá.
- **Nombres con espacios/guiones** (ej. "Puyehue - Cordon Caulle") → siempre `encodeURIComponent` en URLs.
- **`VOLCANES_LANDSAT_ZONAS` ya no existe** (el modo Landsat se fue a su propio repo).
  `PERSONAL_ZONAS` sí. Verificado el 30-ago-2026 sobre el HTML servido.
- **Las coordenadas tienen un solo dueño: `config_sentinel2.py`.** `docs/volcanes.js` y
  `centroides_volcanes.kml` se derivan de ahí (`scripts/generar_volcanes_js.py`,
  `scripts/generar_kml.py`). No editarlos a mano: el KML pasó meses con las coordenadas
  de Antuco bajo el nombre de Nevados de Chillán justamente por ser una copia con vida
  propia. `python scripts/generar_kml.py --check` falla si divergen.
- **Vistas zoom** (8 en total: Melimoyu_Conos_Eruptivos, Mentolat_Sismicidad_VT, Hudson_Ultima_Erupcion, Lascar_Crater, Isluga_Crater_Fumarola, Copahue_Crater_Lake [2026-06-04], + Nevados_de_Chillan_Crater_Nicanor, Nevado_de_Longavi_Crater [2026-06-15]) viven en `config_sentinel2.py:VOLCANES` con campo extra `vista_zoom_de` que apunta al volcán padre. Se agregan exportando desde `revision_volcanes.html` y regenerando `docs/volcanes.js`.

## Tonalidad y processing

### Sentinel-2 evalscripts (`config_sentinel2.py`)

**RGB con sRGB encoding** — matchea Copernicus Browser:
```js
function sRGB(c) {
  return c <= 0.0031308 ? 12.92*c : 1.055*Math.pow(c, 1.0/2.4) - 0.055;
}
function evaluatePixel(s) {
  return [sRGB(2.5*s.B04), sRGB(2.5*s.B03), sRGB(2.5*s.B02)];
}
```

**ThermalFalseColor LINEAL** — gamma rompe contraste térmico, las anomalías rojas se aplanan:
```js
function evaluatePixel(s) {
  return [2.5*s.B12, 2.5*s.B11, 2.5*s.B04];  // sin sRGB
}
```

### GIF thermal con MAXCOVERAGE

**Crítico:** `Image.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE)`.
ADAPTIVE/MEDIANCUT pierden 44/44 pixeles rojos (anomalías térmicas), MAXCOVERAGE preserva todos.
Aplicar SOLO a thermal — RGB usa ADAPTIVE normal.

## Composites Landsat

| Composite | Bandas | Uso | Rango |
|-----------|--------|-----|-------|
| RGB       | B4-B3-B2 | Color natural | — |
| SWIR      | B7-B6-B4 | Anomalías intensas (>300°C) | azul=nieve, rojo=calor |
| THERMAL   | B10 TIRS | Temperatura superficial difusa | -20°C → 80°C |

⚠️ **L8 TIRS-1 B11 tiene stray light** 0.61K residual (Barsi 2022) → usar B10 monocanal de L8 y L9.

## Cron automático

| Workflow | Cron | Qué hace |
|---|---|---|
| `vigilante.yml` | cron-job.org, cada 15 min de 17 a 03 UTC | Consulta gratis (0 PU) y lanza `copernicus.yml` sólo si hay imagen nueva. Grupo propio, nunca `push-main`. Ver `CRON_EXTERNO.md` |
| `copernicus.yml` | lo lanza `vigilante.yml`; respaldo `*/15 17-21` y `0-3` UTC (GitHub ejecuta ~2 al día) | Descarga S2 + GIFs dashboard + JSON próximas pasadas. A mano: modo `completo`, gasta cuota |
| `change_analysis.yml` | `0 22 30 * * *` (22:30 UTC) | Análisis V2 + change_results.json |
| `spectral_indices.yml` | configurar | NDVI/NBR |
| `retencion_diaria.yml` | diario | purga imágenes >45 días |
| `calidad_imagenes.yml` | `30 23 * * *` | corre `auditoria_imagenes.py` sobre los dos repos y falla solo con hallazgos altos **nuevos** contra `tasks/auditoria_baseline.json` |
| `pruebas.yml` | en cada PR y en cada cambio de código a `main` | corre la suite, sin secrets ni cuota |
| `deploy.yml` | push a `main`, y al terminar bien el análisis o la retención | publica el sitio. Los pushes de los robots no lo disparan |

**Auth:** `SH_CLIENT_ID` y `SH_CLIENT_SECRET` en GitHub Secrets. `sentinel2_downloader.py` aborta con `SystemExit` en 401/403 — fail-fast, sin fallas silenciosas.

## Hora de paso Sentinel-2 sobre Chile

Empírico (1.526 obs analizadas):
- **10:43–10:55 hora Chile** (UTC-4), todos los volcanes
- Ciclo por satélite: **exactamente 10 días**
- Combinada (3 sats 2A/2B/2C): **2.3 d** Villarrica/Melimoyu, **4.1 d** Hudson, **4.6 d** Lascar
- Disponibilidad L2A: 6-12h después del paso

## Detección de cambios (desde el 25 dic 2026)

- **La nube la decide sólo `mascara_nube.py`**, con la clasificación oficial: `<fecha>_SCL.png` en Sentinel-2 (la baja
  `scripts/bajar_scl.py` de una copia pública en AWS, 0 PU) y `<fecha>_NUBE.png` en Landsat (la publica Landsat-v1).
  `nube_fuente` dice de dónde salió. La máscara decide qué se analiza, nunca qué se publica.
- **El foco se busca antes de aplicar la máscara** (`buscar_foco`: B12 saturado con B11 bajo). La QA de Landsat marca
  focos reales como nube. Un foco no baja de ATENCION, y un volcán NUBLADO muestra el último que se vio.
- **Un borde de nube puede parecer foco.** Se descarta sólo si toca nube y además queda a más de 500 m del centro: cada condición
  por separado botaría focos reales de Chillán (`_es_borde_de_nube`, 28-dic-2026).
- **No sirve todavía para priorizar.** El estado es el peor de tres métodos y Mahalanobis, que mide rareza de color
  dentro de la escena, decidió 24 de las 30 entidades elevadas del 29-dic. Umbrales y Mahalanobis se cambian sólo con
  decisión de Nicolás: Tarea 5 de `tasks/PLAN_DETECTOR_2026-12-25.md`.
- Esta sección envejece: contrástala contra `docs/change_detection/change_results.json` antes de creerle.

## Bibliografía y roadmap

**Estudio exhaustivo completado** en `bibliografia/`:
- 5 archivos temáticos, ~149 referencias categorizadas
- 15 PDFs open access bajados (~74 MB)
- 4 notas técnicas (`notas/01..04_*.md`, ~25k palabras con fórmulas + pseudocódigo)
- **`IMPLEMENTACION.md`** = roadmap accionable de 10 mejoras priorizadas

**Quick wins recomendados (Sprint 1, 1 semana):**
1. NHI (Marchese 2019): `(B12-B11)/(B12+B11)` — homogeniza S2/L8/L9 con 1 umbral
2. VRP (Coppola 2016): `18.9 × Apixel × DLMIR` — métrica en Watts comparable MIROVA
3. Filtro NDSI para volcanes con glaciar (Hudson, Villarrica, Lonquimay, Mocho)

## Skills a usar proactivamente

- **`writing-plans`** + **`verification-before-completion`** — cualquier cambio en dashboard
- **`playwright-expert`** — testing E2E del dashboard tras cambios
- **`anthropic-skills:pptx`** — al tocar `ppt_generator.py` o plantillas
- **`anthropic-skills:docx`** — para revisión SERNAGEOMIN
- **`python-pro`** + **`pandas-pro`** — scripts de descarga y metadata
- **`data-visualization`** — timelapses, thermal plots
- **`github-actions-templates`** — workflows de auto-descarga
- **`systematic-debugging`** — cuando Copernicus Data Space falla o cambia API
- **`dispatching-parallel-agents`** — investigación bibliográfica, lectura múltiples PDFs

## Lecciones aprendidas críticas (no repetir errores)

1. **Cuantización thermal:** ADAPTIVE descarta outliers → usar MAXCOVERAGE para preservar anomalías rojas
2. **Evalscripts por preset:** RGB con sRGB, SWIR/thermal LINEAL (gamma rompe contraste térmico)
3. **Dedup misma fecha:** cuando 2 satélites pasan el mismo día, quedarse con el menos nuboso (no arbitrario)
4. **Fail-fast en auth:** 401/403 debe abortar el workflow, no continuar con 0 descargas y SUCCESS
5. **Push de archivos:** archivos críticos pueden quedar `untracked` por sesiones; auditar con `git status --short | grep "^??"` antes de cerrar
6. **PDFs descargados con curl** pueden ser HTML de paywall (5KB) — verificar tamaño y contenido real
7. **Workflows instalan `-r requirements.txt`, NO listas a mano.** Un `pip install requests pandas...` que se olvidó `tifffile` dejó `SWIR_raw` gastando ~33% de PU sin guardar `.npz` (0 en 2810 PNG). Si el script importa algo, requirements.txt debe tenerlo y el workflow debe instalarlo de ahí.
8. **Composites del panel 2:** hay 3 (RGB, ThermalFalseColor B12/B11/B04, **SWIR_B8A B12/B11/B8A**). El dashboard alterna ThermalFalseColor↔SWIR_B8A con `composite2` (toggle en la card SWIR). **SWIR_raw (VRP en Watts) se removio**: lo hace el proyecto aparte VRP Chile (evalscript dormido en config). Backfill limitado a 15 dias via `--dias`. Agregar un composite toca config+downloader+timelapse+index.html+tests (ver `tasks/lessons.md`).

Ver `../CLAUDE.md` para reglas globales del repositorio.
