# STATUS — Copernicus-v1

## 0. Traspaso (cierre del 2026-12-29, 19:45 UTC, sesión v12)

Se trabaja en `C:\dev\Copernicus-v1` (clon parcial). Rama `main`, sin trabajo en curso, sin PR propias abiertas ni worktrees.
Commit del código al cerrar: `94224992`, más el de este traspaso. Nada quedó corriendo desde esta sesión.

### a. Todo en una pantalla
| Qué | Estado | Evidencia |
|---|---|---|
| Focos falsos en bordes de nube y de pasada | En producción y visto en el panel | PR 21. 1.423 escenas: de 42 focos salen 9 falsos y quedan los 33 reales |
| Último foco de un volcán nublado | Visto publicado | Chillán y Villarrica, corrida del 28-dic 02:18 UTC |
| Térmico Landsat del Mapa Interactivo | Publicado | PR 22. De -20 a 80 °C, igual que Landsat-v1 |
| Pruebas automáticas en GitHub | Funcionando | PR 23, `pruebas.yml`: 400 pruebas en verde en ese PR |
| Subida que falla en rojo (análisis, índices, rerender) | Visto en el análisis; índices y rerender sin ver | PR 23, `scripts/subir_a_main.sh` |
| Fila `push-main` sin cancelaciones (`queue: max`) | Fusionado, **efecto sin ver** | PR 23. Salió de la documentación de GitHub |
| Sitio que se publica solo tras el análisis y la retención | Fusionado, **sin ver dispararse** | PR 24, `deploy.yml` |
| Detector, corrida del 29-dic 05:44 UTC | 12 ALERTA, 18 ATENCION, 21 NUBLADO | **Mahalanobis decide 24 de las 30 elevadas.** No sirve para priorizar |
| Nevados de Chillán, 28-dic | Foco real, visto en la imagen | Cráter Nicanor y franja por el flanco, unos 15.000 m² |
| Índices del 28 al 29-dic | No publicados | Detenidos en el checkout, cortados a los 45 min |

Pruebas: 405 en verde sobre el código de `94224992`.

### b. Decisiones que espera el dueño
| # | Pregunta | Desde | Recomendación |
|---|---|---|---|
| 1 | Credencial de la cuenta 1 y saldo de la cuenta 2 | 25-dic | Sólo puede hacerlo el dueño. La cuenta 1 seguía rechazada el 25-dic. Pasos en la sección g del bloque anterior |
| 2 | Mahalanobis: que deje de elevar el estado, o recalibrarlo | 25-dic | Que deje de elevar solo. Desde el 1-ene, con una semana de datos |
| 3 | Cirro contado como nube cuando se suma a mucha nube | 25-dic | Verlo junto con la 2 |
| 4 | Centro de Cay, unos 100 m | 25-dic | Correrlo en enero, con cuota nueva |
| 5 | Centro de Copahue | 25-dic | Dejarlo: tiene vista zoom |
| 6 | Ficha de transparencia: titularidad, acto administrativo y canal | 25-dic | Entregarlos |
| 7 | Reclonar `C:\dev\Copernicus-v1` para recuperar espacio | 28-dic | Sí, entre sesiones. Ver sección d |

`Mirova-v1` y `Mirova-v1-codigo` ya no se siguen aquí: los tomó la revisión de disco,
`C:\Users\nmend\OneDrive\Escritorio\claude\LIMPIEZA_2026-12-28\CONSOLIDADO.md`.

### c. Lo aprendido
Quedó en `tasks/lessons.md`, bloque del 2026-12-29. Reglas que valen para todo el workspace:
- `git merge --ff-only` y `git pull` muestran un resumen que, en un clon parcial, **baja todas las imágenes del rango**. Usar `--no-stat`.
- En un grupo de `concurrency`, GitHub guarda una sola corrida en espera y cancela la anterior sin avisar. Se corrige con `queue: max`.
- Un push hecho con `GITHUB_TOKEN` no dispara workflows: comprobar la página publicada, no sólo el repositorio.

Qué trabó: el análisis de la noche se canceló y hubo que lanzarlo a mano. Revisarlo temprano evita esperar un día.

### d. Problemas abiertos e hipótesis
- CONFIRMADO: `calidad_imagenes.yml` da falsa alarma con Landsat. Exige 10 imágenes en 7 días, pero Landsat pasa cada 8 y casi todos los volcanes
  caen en el mismo par de fechas (20 y 21-dic, luego 28 y 29-dic). Arreglo corto: ventana de Landsat más larga en `scripts/comparar_auditoria.py`.
- CONFIRMADO: `.git` pasó de 1,7 a 2,8 GB entre el 28 y el 29-dic. SOSPECHA: por los resúmenes de `git merge` descritos en c.
  Para achicarlo hay que reclonar; antes, copiar `.env`, `.claude\launch.json`, `.git\info\sparse-checkout` y los tres archivos sin versionar.
- CONFIRMADO: `redescargar_todos_volcanes.yml` borra las imágenes antes de reponerlas. No usarlo, menos aún al reparar la cuenta 1.
- CONFIRMADO: `deteccion_cambios.yml` puede quedar en verde sin subir. Está deshabilitado y no corre desde mayo.
- CONFIRMADO: `alerta_cron_caido.yml` avisa de fallas, no de cancelaciones.
- Issues 5 y 6 siguen abiertos. El 5 (monitoreo) ya volvió a verde; el 6 (calidad) es la falsa alarma de Landsat.
- Heredado del bloque anterior, sin volver a comprobar: la hora de paso S2 se anuncia 9 a 29 min antes; en Villarrica la lámina del PPT muestra
  el foco del 27-nov con la frase fija que dice que no hay anomalías.
- SOSPECHA: Isluga, su vista zoom y Ollagüe salen ALERTA térmica sin foco. No se revisaron contra la imagen.
- SOSPECHA: la SCL distingue nieve de nube en invierno. Sólo se midió con escenas de octubre a diciembre.
- SOSPECHA: la cuenta 2 se agota antes de enero. El saldo no se ha leído.
- SOSPECHA: los focos falsos vienen del desfase entre bandas donde se unen dos detectores. Se ve la línea de color, no se midió.
- **Límite de la regla nueva:** un foco real, lejos del centro y pegado a nube, no se protege en esa escena. Los 500 y 100 m se eligieron
  mirando las mismas escenas con que se probaron.

### e. Cerrado, no rehacer
- Descartar focos sólo por la máscara de nube: botaría el del Nicanor del 30-nov, 100 % clasificado como nube.
- Descartarlos sólo por distancia: botaría el de Chillán del 27-nov, a unos 900 m del centro, en el flanco y despejado.
- Serie térmica Landsat en este panel: ya la hace VRP Chile en laboratorio (S244). Consumirla, no duplicarla.
- `C:\Users\nmend\AppData\Local\Temp\claude\s\639872318626` **no se puede borrar todavía**: scripts de la auditoría leen `scratchpad\snap`.
  El informe de limpieza de Copernicus lo daba por borrable y estaba equivocado; lo corrige `CONSOLIDADO.md`.

Medición de focos (scripts, 33 escenas en la carpeta `png` y lámina) y notas de la v10, sin otra copia fuera de este disco:
`C:\Users\nmend\OneDrive\Escritorio\claude\Automatizacion web\_auditorias\2026-12-25_copernicus\` (`focos_2026-12-28` y `notas_v10`).

### f. Prompt para la próxima sesión
```text
Título: v13 Copernicus: corridas de la noche y umbrales del detector
/retomar
Proyecto Copernicus-v1 en C:\dev\Copernicus-v1. Lee CLAUDE.md, el bloque 0 de C:\dev\Copernicus-v1\STATUS.md y
tasks/PLAN_DETECTOR_2026-12-25.md. Comprueba contra el remoto y contra la página publicada antes de creerle a nada.
Orden:
1) Corridas de la noche del 29 al 30-dic (suelen partir entre las 01:45 y las 04:20 UTC): que deploy.yml se dispare solo
(evento workflow_run) tras el análisis y la retención, que los índices se publiquen y que nada quede cancelado en la fila.
Revisa cada foco nuevo contra la imagen.
2) Pregunta al dueño por las dos cuentas de Copernicus y recuérdale el token de GitHub de C:\Users\nmend\.claude\settings.json.
3) Falsa alarma de Landsat en calidad_imagenes.yml: arreglo corto, con prueba y PR.
4) Desde el 1-ene-2027, Tarea 5 del plan: tabla de qué método decide cada estado con una semana de datos. Decide el dueño.
Listo cuando: el sitio se vio publicarse solo y la tabla de la Tarea 5 está entregada.
Reglas: no gastar cuota de Copernicus ni lanzar rerender o redescargar_todos; pasadas parciales se publican tal como quedan;
lógica en rama y PR, y fusionar sólo con el sí del dueño; no abrir sesiones con worktree de la app: usar git worktree add
--no-checkout y, unido con &&, cd y sparse-checkout (con MSYS_NO_PATHCONV=1 en Git Bash). En este clon, git merge y git pull
siempre con --no-stat. No versionar ESPEC_REVISION_TURNO_OVDAS.md, docs/revision_turno.html ni centros_nuevos_2026-12-24.jpg.
Otras sesiones: S1 Workspace lleva la limpieza de disco; VRP Chile, la serie térmica Landsat.
Archiva la v12 (local_b1319004-a177-4081-b59b-fa469ab22373): nada lo impide.
Si no alcanza, cierra al terminar un paso completo y con sus pruebas en verde.
```

## 0-prev-v11. Traspaso (cierre del 2026-12-25, 20:45 UTC, sesión v11)

Se trabaja en `C:\dev\Copernicus-v1` (clon parcial y liviano). Rama `main`, sin trabajo en curso, sin PR propias abiertas ni worktrees.
Commit del código al cerrar: `ef5cbd6b`, más el de este traspaso.

### a. Todo en una pantalla
| Qué | Estado | Evidencia |
|---|---|---|
| Nube en Sentinel-2 (SCL de AWS, 0 PU) | En producción | PR 13; 885 de 886 fechas bajadas en la primera corrida |
| Nube en Landsat (QA_PIXEL del USGS) | En producción | Landsat-v1 PR 3; 433 de 521 escenas, incluida la última de los 43 volcanes |
| Foco visible no se borra ni queda NORMAL, en ambos satélites | En producción | PR 14, 15 y 16; 346 escenas S2 y 110 Landsat sin foco falso con núcleo saturado |
| Primera corrida del detector nuevo (11:26 UTC) | Correcta | 39 NUBLADO, 11 ALERTA, 1 ATENCION; antes 1, 27 y 18 (y 5 NORMAL) |
| Un volcán nublado recuerda su último foco | Fusionado, **sin ver publicado** | PR 17; probado con imágenes reales de Villarrica y Chillán |
| Página Alta Resolución | Retirada | PR 18; la dirección da 404 |
| PPT mensual en la plantilla institucional 16:9 | Publicado | PR 19; los GIF no se han visto moverse en modo presentación |
| Mapa Interactivo: NDVI, paneles y textos | Publicado | PR 20; bosque 0,88 en S2 y 0,90 en Landsat |
| Umbrales y Mahalanobis (Tarea 5 del plan) | **Sin empezar, a propósito** | `tasks/PLAN_DETECTOR_2026-12-25.md` |
| Disco C | De 6,7 a 37 GB libres | sección e |

Pruebas: 356 en verde sobre `main` con todo fusionado.

### b. Decisiones que espera el dueño
| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Credencial de la cuenta 1 y saldo de la cuenta 2 | Pasos en la sección g | Antes del 27-dic; sólo puede hacerlo el dueño |
| 2 | Mahalanobis, que decidió 9 de las 12 entidades elevadas | que deje de elevar el estado, o recalibrarlo | Que deje de elevar solo; verlo con una semana de datos, desde el 1-ene |
| 3 | Cirro: Melimoyu y su vista zoom salen ALERTA falsa | contarlo como nube cuando se suma a mucha nube | Sí, junto con la decisión 2 |
| 4 | `Mirova-v1` en OneDrive (12 GB, 26 archivos sin guardar) y `Mirova-v1-codigo` (21 commits sin subir) | revisar y achicar, o dejar | Revisarlos en una sesión de Mirova: es lo que más disco ocupa |
| 5 | Centro de Cay | dejarlo, o correrlo unos 100 m | Correrlo en enero, con cuota nueva |
| 6 | Centro de Copahue | dejarlo, o centrar en el cráter activo | Dejarlo: tiene vista zoom |
| 7 | Ficha de transparencia (Resolución 372) | entregar titularidad, acto administrativo y canal | Entregarlos; el detector ya está |

### c. Lo aprendido
Lo propio del proyecto quedó en `tasks/lessons.md`, bloque del 2026-12-25. Reglas que valen para todo el workspace (proponer en la memoria global):
- Una máscara oficial también se equivoca justo en lo que importa: la QA de Landsat marca focos como nube. Probarla contra los casos reales.
- Las pruebas en rojo se comprueban con el código viejo antes de escribirlas en el plan: una de ellas no fallaba.
- Los worktrees que crea la app no respetan el sparse checkout.
- Antes de borrar un clon «todo subido», `git clean -ndx`: Landsat-v1 tenía un `.env` sólo ahí.

### d. Problemas abiertos e hipótesis
- CONFIRMADO: el térmico Landsat del Mapa Interactivo se satura sobre unos -5 °C y sale casi todo amarillo (`rescale` 14000,35000). Arreglo
  corto: el rango documentado es -20 a 80 °C, cerca de 30470,59730.
- CONFIRMADO: `redescargar_todos_volcanes.yml` borra 6 productos y repone 3. **Al reparar la cuenta 1 vuelve a poder ejecutarse.** No usarlo.
- CONFIRMADO: ningún workflow corre las pruebas; análisis, índices y rerender pueden terminar en verde sin haber subido nada.
- CONFIRMADO: la hora de paso S2 se anuncia 9 a 29 min antes de la real.
- CONFIRMADO: en la copia liviana, `tests/test_cog_viewer.py` no encuentra `docs/experimental/cog_viewer.html`. Correrla en un worktree que
  incluya esa carpeta; un hook impide cambiar el sparse de la carpeta principal.
- CONFIRMADO: en Villarrica la lámina del PPT muestra el foco del 27-nov con la frase fija que dice que no hay anomalías. Se corrige a mano.
- SOSPECHA: Isluga, su vista zoom y Ollagüe salen ALERTA por cambio térmico. No se miraron contra la imagen.
- SOSPECHA: la SCL distingue nieve de nube en invierno. Sólo se midió con escenas de octubre a diciembre.
- SOSPECHA: la cuenta 2 se agota antes de enero (estimación, unas 9.200 de 10.000 PU el 25-dic).
- SOSPECHA: el margen del núcleo saturado es chico (0,98 contra 1,00). Revisar cada foco nuevo la primera semana.

### e. Cerrado, no rehacer
- Regla de color en vez de SCL: descartada como fuente principal. Detecta 38 de 40, igual, pero da 66 % de nube falsa en Tupungatito
  13-dic. Queda de respaldo.
- Cirro (SCL 10) como nube: descartado por ahora, daba 79 % falso en Antillanca 15-dic.
- Criterio estricto con B04 sin recorte: no sirve sobre nieve, seguía en 0 de 254 píxeles el 23-nov.
- Pedir la SCL a Copernicus: 154 PU al mes contra 0 de la copia pública.
- El caso Mocho de la auditoría (V3-02) sólo daba NORMAL en escenas con 92 % o más de nube.
- Pasadas parciales: se publican tal como quedan. Frase fija del PPT: se deja.
- Espacio liberado: descargas de git a medias (Copernicus, Mirova-v1, Mirova-v1-codigo), copias temporales de sesiones viejas,
  `C_deteccion\trabajo` de la auditoría (la rehace `02_bajar.py`) y el clon pesado de Landsat-v1, cambiado por uno liviano en la misma ruta
  con su `.env` y `.claude`.

### f. Preguntas sin responder
Ninguna quedó sin respuesta en texto.

### g. Cuentas de Copernicus, paso a paso
1. Entrar a https://shapps.dataspace.copernicus.eu/dashboard/ con la cuenta 2 y leer Processing units y Requests del mes (tope 10.000 cada uno).
2. Entrar con la cuenta 1, User Settings, OAuth clients: ver si el cliente está vencido o inactivo. Crear uno nuevo, sin marcar SPA.
3. Copiar ID y secreto antes de cerrar y cargarlos en GitHub como `SH_CLIENT_ID` y `SH_CLIENT_SECRET`. Los `_2` son de la cuenta 2.
4. En la descarga siguiente, el registro debe decir «Token obtenido (cuenta 1». Actualizar `REGISTRO_CREDENCIALES.md`.

### h. Prompt para la próxima sesión
```text
Título: v12 Copernicus: verificar el último foco y seguir con lo pendiente
/retomar
Proyecto Copernicus-v1 en C:\dev\Copernicus-v1. Lee CLAUDE.md, el bloque 0 de STATUS.md y tasks/PLAN_DETECTOR_2026-12-25.md. Comprueba contra
el remoto antes de creerle a nada.
Orden: 1) corrida del detector posterior a las 22:30 UTC del 25-dic: Nevados de Chillán nublado debe mostrar su último foco; revisa cada foco
nuevo contra la imagen. 2) Cuentas de Copernicus: ver si el dueño ya las revisó. 3) Térmico Landsat del Mapa Interactivo saturado (arreglo
corto, con prueba y PR). 4) Guardas: que un workflow corra las pruebas y que análisis, índices y rerender fallen si no suben. 5) Desde el
1-ene-2027, Tarea 5 del plan con una semana de datos: tabla de qué método decide cada estado, y la decisión es del dueño.
Reglas: no gastar cuota de Copernicus ni lanzar rerender o redescargar_todos; no filtrar ni retirar pasadas parciales; lógica en rama y PR, y
fusionar sólo con el sí del dueño; en este repo no abrir sesiones con worktree de la app (copian 2 GB cada una): usar git worktree add
--no-checkout y git checkout. No versionar ESPEC_REVISION_TURNO_OVDAS.md, docs/revision_turno.html ni centros_nuevos_2026-12-24.jpg.
Si no alcanza, cierra al terminar un paso completo y con sus pruebas en verde.
```

## 0-prev. Traspaso (cierre del 2026-12-25, 07:40 UTC)

Se trabaja en `C:\dev\Copernicus-v1` (clon parcial y liviano). Rama `main`, sin trabajo en curso al cerrar.

### a. Todo en una pantalla
| Qué | Estado | Evidencia |
|---|---|---|
| Sala: 4 grupos parejos y Prioritarios | Publicado | PR 8; 262 y 348 px por imagen a 1080x1920 |
| Aviso de imagen nueva que tapaba la Sala | Corregido y publicado | PR 9; banda de 34 px |
| 14 volcanes recentrados, S2 y Landsat | Publicado | PR 8 y Landsat-v1 PR 2; `tasks/CENTROS_2026-12-24.md` |
| Imágenes rehechas | S2 completo; Landsat con 9 escenas antiguas, que se conservan | comparación de blobs |
| Auditoría con verificación independiente | Terminada: 105 hallazgos, 71 verificados | síntesis local, ver abajo |
| Arreglos de Sala, panel, Cambios y avisos | Publicados | PR 11 |
| Cron externo del vigilante | Funcionando (el bloque del 16-dic que lo da por pendiente es histórico) | corridas `workflow_dispatch` cada 15 min |
| Detección de cambios | **Sin tocar**: es lo siguiente | frente C y verificador V3 |

Síntesis: `C:\Users\nmend\OneDrive\Escritorio\claude\Automatizacion web\_auditorias\2026-12-25_copernicus\SINTESIS.md`.

### b. Decisiones que espera el dueño
| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Credencial de la cuenta 1 y saldo de la cuenta 2 | renovar y revisar en Copernicus Data Space | Antes del 27-dic; sólo puede hacerlo el dueño |
| 2 | Centro de Copahue | dejar la cadena de cráteres, o centrar en el cráter activo (a 72 % del radio) | Dejarlo: tiene vista zoom del cráter |
| 3 | Centro de Cay | dejarlo, o correrlo unos 100 m para no rozar la pasada vecina | Correrlo en enero, con cuota nueva; rehace sus imágenes |
| 4 | Ficha de transparencia (Resolución 372) | entregar titularidad, acto administrativo y canal de consulta | Entregarlos y redactarla después del detector |
| 5 | `ESPEC_REVISION_TURNO_OVDAS.md` y `docs/revision_turno.html` | publicar o mantener fuera de git | Fuera de git: el repo es público y describen un flujo interno. Respaldo en `Automatizacion web\_respaldo_copernicus`, junto con `centros_nuevos_2026-12-24.jpg` |

### c. Lo aprendido
- Propio: una pantalla se prueba con **cada banda y aviso visible**, no sólo en su estado normal (PR 9).
- Propio: mover un centro puede meter una pasada vecina que apenas roza el encuadre (Cay). Revisar huellas antes.
- Propio: el buscador trae 50 resultados sin paginar; un re-render de 45 días puede no llegar a las fechas viejas.
- Propio: en este clon, `git ls-tree -l` y un push sin `git fetch` previo se ponen a bajar imágenes.
- General: el texto de un mensaje de error no es la causa («cuenta sin PU» era una credencial rechazada).
- General: una cuota o límite anotado en un documento se confirma en la fuente antes de gastar (30.000 contra 10.000).
- General: tras un proceso por lotes en verde, comparar archivo por archivo qué cambió de verdad.

### d. Problemas abiertos e hipótesis
- CONFIRMADO: la detección no reconoce la mayoría de las nubes y publicó NORMAL focos reales (Villarrica 23-nov, Nicanor 24-oct).
- CONFIRMADO: ningún workflow corre las pruebas; revertir 9 defensas térmicas las deja en verde.
- CONFIRMADO: análisis, índices y rerender pueden terminar en verde sin haber subido nada.
- CONFIRMADO: la hora de paso S2 se anuncia 9 a 29 min antes (Láscar 14:49 UTC, el panel dice 14:27).
- CONFIRMADO: `redescargar_todos_volcanes.yml` borra 6 productos y repone 3. No usarlo.
- SOSPECHA: la cuenta 2 se agota entre el 27 y el 29-dic (estimación, unas 9.200 de 10.000 PU).
- SOSPECHA: 13 térmicas Landsat quedaron idénticas por ser nube fría de un solo color.
- SOSPECHA: el segundo intento de Pages y el aviso de descargas del vigilante funcionan; no se han visto ante una falla real.

### e. Cerrado, no rehacer
- **Pasadas parciales: se publican tal como quedaron** (aprobado por Nicolás el 2026-12-25). No filtrar ni retirar por poco dato (PR 12).
- Frase fija del PPT: se deja; el PPT se revisa antes de usarlo (decidido por Nicolás el 2026-12-25).
- La carpeta de OneDrive está vacía a propósito desde el 2026-09-20.
- «Calor no visible» de la auditoría de calidad: en 4 de 4 escenas era nube o nieve brillante, no calor.
- Repetir el re-render Landsat no cambia las 9 escenas antiguas: falló dos veces, por cobertura.

### f. Prompt para la próxima sesión
```text
/retomar
Proyecto Copernicus-v1 en C:\dev\Copernicus-v1. Lee CLAUDE.md, el bloque 0 de STATUS.md y la SINTESIS de la auditoría del
2026-12-25; después C_deteccion\INFORME.md y V3\INFORME.md. Comprueba contra el remoto antes de creerle a nada.
Trabajo: detección de cambios. Primero un plan (writing-plans) y pruebas en rojo con casos reales (test-driven-development):
1) máscara de nube, S2 y Landsat, midiendo la cuota que agregue; 2) que el filtro de nieve no borre focos; 3) que un foco
visible no quede NORMAL por la regla de consistencia; 4) umbrales y Mahalanobis, sólo con Nicolás.
Casos: Villarrica 23-nov, vista Nicanor 24-oct y las seis ALERTA por cruce que eran nube.
Antes de programar, muestra el plan y espera aprobación. No gastes cuota de Copernicus: no lances rerender ni descargas.
No retires ni filtres pasadas parciales. Si la sesión no alcanza, cierra al terminar un paso completo y con sus pruebas en verde.
```

## Detector: nube y focos (2026-12-25)
Plan, mediciones y riesgos en `tasks/PLAN_DETECTOR_2026-12-25.md`. Los estados del historial anteriores a la fusión se calcularon con
la nube como terreno: no comparar rachas de antes y después.
- La nube sale de la clasificación oficial: `<fecha>_SCL.png` (AWS, 0 PU) y `<fecha>_NUBE.png` (Landsat-v1). La decide sólo `mascara_nube.py`.
- `nube_fuente` dice de dónde salió. «color» o «ninguna» de forma sostenida significa que la bajada está fallando.
- La máscara decide qué se analiza. No retira ni filtra imágenes publicadas.
- Sin tocar: umbrales, Mahalanobis, autoconfirmación con la misma imagen (C03) y «Anomalía SWIR» (C15). Se deciden con una semana de datos.

## 0-prev-2. Auditoría (2026-12-25)
105 hallazgos, 71 verificados. Síntesis y orden de arreglo en el equipo local:
`Automatizacion web\_auditorias\2026-12-25_copernicus\SINTESIS.md`. Corregidos: PR 9, 10 y 11.
- **La detección de cambios no debe usarse para priorizar**: no reconoce la mayoría de las nubes y publicó NORMAL focos reales.
  Siguiente paso: plan y pruebas para la máscara de nube, después el filtro de nieve, y recién entonces umbrales.
- **Cuota**: el tope oficial es de 10.000 PU al mes por cuenta. No lanzar `rerender.yml` sin mirar el saldo.
- No usar «Re-descargar TODOS los Volcanes»: borra 6 productos y repone 3.
- Por ver en una falla real: segundo intento de Pages y aviso de descargas lanzadas por el vigilante.

## Sala por grupos y centros corregidos (2026-12-24)
La Sala reparte los 43 volcanes en 4 grupos parejos (11, 11, 11 y 10, de norte a sur) más Prioritarios. Los marcadores
antiguos (`?zona=Sur`) abren un grupo. La lista de prioritarios se edita solo en `scripts/generar_volcanes_js.py`.
Se recentraron 14 volcanes, también en Landsat-v1: evidencia y pasos al fusionar en `tasks/CENTROS_2026-12-24.md`.
Imágenes rehechas el 25-dic: Sentinel-2 completo; en Landsat quedan 9 escenas con el encuadre antiguo (Macá 5, Parinacota 2,
Tatara-San Pedro 2), casi todas bordes de pasada. Se conservan. Pendiente: decidir el centro de Copahue.
**Criterio (aprobado por Nicolás el 2026-12-25)**: una pasada parcial se publica tal como quedó; no se filtran ni se retiran imágenes
por tener poco dato. Por eso se quitó el filtro del PR 10 y se repusieron las 7 fechas de Cay.

## Cron externo del panel (2026-12-16)
Causa de la demora: GitHub ejecuta ~2 corridas al día de las 36 declaradas. Solución en pull request:
`vigilante.yml` + cron-job.org. Línea base, diseño y pasos pendientes en `CRON_EXTERNO.md`.
Pendiente: fusionar, crear el token y el trabajo, y a la semana medir con `scripts/medir_demora.py`.

## Estado histórico (2026-05-10)
Dashboard operativo en GitHub Pages con cron automático funcionando 2× día.
Change Detection V2 multi-sensor activo, 49 entidades monitoreadas (43 volcanes + 6 vistas zoom).
Bibliografía exhaustiva consolidada con roadmap de implementación.

## Objetivo
Dashboard principal de monitoreo volcánico: 43 volcanes chilenos + 6 vistas zoom adicionales (49 entidades),
Sentinel-2 + Landsat 8/9, con change detection automático diario y predicción de pasadas satelitales.

## Completado (orden cronológico)

### Detección de cambios (V2 multi-sensor)
- `change_analysis.py` — analiza Sentinel-2 + Landsat independientemente, combina estados
- Confirmación cruzada: ambos sensores en ATENCION → sube a ALERTA
- Z-score por volcán y por sensor (calibrado contra variabilidad propia)
- Consistencia temporal por sensor (namespace `volcan::sensor`)
- Índices espectrales (NDVI/NBR/SWIR) solo para Sentinel-2
- `.github/workflows/change_analysis.yml` — cron 22:30 UTC + workflow_dispatch
- `change_history.json` — combinado a nivel volcán + desglose por sensor

### Visores nuevos del dashboard
- `docs/change_detection.html` — zona-stats cards, history bar chart, badges consistencia
- `docs/experimental/cog_viewer.html` — Leaflet + Microsoft Planetary Computer STAC (tiles en vivo)
- `docs/ayuda.html` — manual de uso con explicación sensores, bandas, frecuencias
- `docs/proximas_pasadas.html` — predicción próximas pasadas con countdown en vivo
- `docs/gif_builder.html` — constructor GIF interactivo client-side (gif.js)

### Tonalidad y fixes visualización (V5.2)
- RGB con encoding sRGB en evalscript → matchea Copernicus Browser
- Thermal SWIR sigue lineal (gamma rompe contraste térmico)
- GIFs thermal con MAXCOVERAGE 256 colores → preserva anomalías rojas
  (ADAPTIVE descartaba outliers que son los hot pixels críticos)
- Resolución 800×800 uniforme dashboard + PPT
- Escala km sin redondeo: `f"{escala_km:g} km"` (1.5, 3.3 exactos)
- Comparador con `agregarEscalaAImagen` (canvas) en lugar de CSS hardcoded

### PPT mensual
- Plantilla nueva "Trabajando para usted" en `docs/plantillas/Cambios_morfologicos.pptx`
- Backup en `Cambios_morfologicos_backup_pre_FORMATO.pptx`
- Fix orden RGB/Thermal: la plantilla nueva tenía tops casi iguales (diferencia 0.01cm)
  → reescrito `ppt_generator.py` para emparejar imágenes con subtítulos por proximidad horizontal
- VOLCANES_ACTIVOS extendido con las vistas zoom (6 en total al 2026-06-04)

### Descarga y cron
- 49 entidades (43 volcanes + 6 zoom views), abril 1-30 + extensión mayo Melimoyu
- Workflow `copernicus.yml` corre 2× día (10 UTC + 20 UTC = 6h y 16h Chile)
- Workflow ahora regenera también `proximas_pasadas.json` automáticamente
- Auth Copernicus actualizado en GitHub Secrets (creds nuevos `sh-e103ec7b-...`)
- Fail-fast en `sentinel2_downloader.py`: si 401/403 aborta con `SystemExit`
  (antes el workflow daba SUCCESS aunque no bajara nada)
- Dedup misma fecha (2 satélites mismo día) → queda siempre el menos nuboso
- 228 imágenes nuevas mayo 1-5 + JSON regenerado: 1.329 fechas totales

### Modificación de coordenadas (revisión SERNAGEOMIN)
Cambios aplicados a 10 volcanes según `GIF_VOLCANES_REVISION_v1.docx`:
- Antuco, Villarrica (radio 1.5→1 km), Quetrupillan (5.5→8.5 km)
- Lanin, Mocho-Choshuenco (radio 5→6 km), Antillanca-Casablanca
- Yate (radio 4.5→5 km), Huequi (radio 1.5→2 km)
- Melimoyu, Mentolat (lat/lon ajustados)

3 vistas zoom adicionales agregadas (las primeras 3 del total de 6):
- `Melimoyu_Conos_Eruptivos` (lat -44.057878, lon -72.786587, 4 km)
- `Mentolat_Sismicidad_VT` (lat -44.684081, lon -73.195247, 3.5 km)
- `Hudson_Ultima_Erupcion` (lat -45.950731, lon -72.989386, 4 km)

Posteriormente (2026-06-04) se agregaron otras 3 vistas zoom → 6 en total:
`Lascar_Crater`, `Isluga_Crater_Fumarola`, `Copahue_Crater_Lake`.

### Badge "NUEVA HOY" en multi-volcán
- Helper `esNuevaHoy(fecha)` compara con día actual UTC-4 (Chile)
- Panel del volcán con borde rojo pulsante + pill 🆕 cuando ultima fecha === hoy
- Aplicado a los 4 modos multi (zona, personal, riesgosos, individual)

### Bibliografía consolidada (`bibliografia/`)
- 5 archivos temáticos con ~149 referencias categorizadas
- 15 PDFs open access descargados (~74 MB)
- 4 archivos `notas/0X_*.md` con extractos técnicos densos (~25.000 palabras)
- `IMPLEMENTACION.md` — roadmap accionable de 10 mejoras priorizadas con pseudocódigo
- Hallazgos clave: implementar NHI (Marchese 2019), calcular VRP (Coppola 2016),
  filtro NDSI para glaciares, Mahalanobis sobre Z-score, CCDC harmonic baseline

### Documento revisión SERNAGEOMIN
- `GIF_VOLCANES_REVISION_v1.docx` — devuelto editado con cambios + 3 zoom views

## Pendiente
- Integrar link NHI-v1 en dashboard principal
- Vantor URL exacta confirmar (Vantor = Maxar Intelligence rebranding oct 2025)
- Sprint 1 IMPLEMENTACION: NHI + VRP + NDSI glaciar (1 semana)
- Sprint 2: Mahalanobis + enriquecer metadata.csv (1 semana)
- Sprint 3: vistas zoom triple + CCDC harmonic (1-2 semanas)
- Sprint 4 opcional: BIT Transformer DL (3-4 semanas)
- Bajar manualmente ~24 papers MDPI/Elsevier (DOIs en `bibliografia/BIBLIOGRAFIA.md`)
- Re-bajar `Romero2024_SVZ_Review.pdf` (es HTML 37KB, no PDF real)

## Arquitectura

```
Copernicus-v1/
├── docs/
│   ├── index.html                          Dashboard principal
│   ├── ayuda.html                          Manual de uso
│   ├── proximas_pasadas.html               Visor predicción S2
│   ├── proximas_pasadas.json               JSON regenerado 2×día
│   ├── gif_builder.html                    Constructor GIF interactivo
│   ├── change_detection.html               Visor change detection
│   ├── fechas_disponibles_copernicus.json  Índice global fechas (1.329)
│   ├── experimental/
│   │   └── cog_viewer.html                 Leaflet + Planetary Computer
│   ├── change_detection/
│   │   ├── change_results.json             Estado actual 49 entidades
│   │   └── change_history.json             Histórico V2
│   ├── lib/
│   │   ├── gif.js                          Constructor GIF (33 KB)
│   │   └── gif.worker.js
│   ├── plantillas/
│   │   ├── Cambios_morfologicos.pptx       Plantilla nueva activa
│   │   └── ..._backup_pre_FORMATO.pptx     Plantilla anterior
│   ├── sentinel2/<volcan>/                 Imágenes + metadata + reportes
│   ├── timelapses/                         GIFs dashboard últimos 30 días
│   └── reportes/                           PPT combinado (gitignored >100MB)
│
├── bibliografia/
│   ├── BIBLIOGRAFIA.md                     Índice maestro 149 refs
│   ├── IMPLEMENTACION.md                   Roadmap accionable 10 mejoras
│   ├── algoritmos_deteccion_cambios.md     (40 refs)
│   ├── sentinel2_swir_thermal_anomalias.md (26 refs)
│   ├── Landsat_Volcanic_Thermal_Bibliography.md (30+ refs)
│   ├── imagenes_comerciales_alta_resolucion.md  (23 refs)
│   ├── monitoreo_satelital_volcanes_chilenos_andinos.md (30 refs)
│   ├── notas/
│   │   ├── 01_MIROVA_MODVOLC.md            ~9000 palabras técnicas
│   │   ├── 02_DeepLearning_ChangeDetection.md
│   │   ├── 03_Chile_Andes.md
│   │   └── 04_CasosEstudio_MultiPlatform.md
│   └── pdfs/                                15 PDFs (~74 MB)
│
├── scripts Python
│   ├── sentinel2_downloader.py             Descarga + fail-fast 401
│   ├── change_analysis.py                  Detección V2 multi-sensor
│   ├── timelapse_generator.py              GIFs PPT
│   ├── timelapse_generator_auto.py         GIFs dashboard 30d
│   ├── gif_optimizer.py                    MAXCOVERAGE para thermal
│   ├── ppt_generator.py                    PPT con orden RGB/Thermal correcto
│   ├── generar_proximas_pasadas.py         Predicción JSON
│   ├── spectral_downloader.py              NDVI/NBR
│   └── config_sentinel2.py                 49 entidades (43 volcanes + 6 zoom views)
│
├── .github/workflows/
│   ├── copernicus.yml                      Cron 2×día (10 + 20 UTC)
│   ├── change_analysis.yml                 Cron 22:30 UTC
│   ├── spectral_indices.yml                NDVI/NBR cron
│   ├── deteccion_cambios.yml               V1 legacy deshabilitado
│   └── (workflows PPT individuales/completos)
│
├── GIF_VOLCANES_REVISION_v1.docx           Editado por SERNAGEOMIN
├── CLAUDE.md                                Instrucciones proyecto
└── STATUS.md                                Este archivo
```

## Notas técnicas

### Tonalidad
- **RGB con sRGB encoding** en evalscript: `function sRGB(c) { return c <= 0.0031308 ? 12.92*c : 1.055*Math.pow(c, 1/2.4) - 0.055; }`
- **Thermal SWIR lineal** (sin gamma): preserva contraste rojo/oscuro de anomalías
- **GIFs thermal MAXCOVERAGE**: `Image.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE)` — ADAPTIVE pierde 44/44 pixeles rojos en Lascar, MAXCOVERAGE preserva 44/44

### Detección de cambios
- Z-score threshold: z>3.0 AND pct>3% → ALERTA; z>2.0 AND pct>1% → ATENCION
- 6 volcanes actualmente en ATENCION (10 mayo 2026): Cay, Hudson, Maca, Ollague, Parinacota, Tupungatito

### Cron y autenticación
- Workflow `copernicus.yml` corre `0 10,20 * * *` UTC
- `sentinel2_downloader.py` ahora aborta explícito en 401/403 → notificación email
- 10 UTC (6h Chile) = antes del paso satélite
- 20 UTC (16h Chile) = después del paso (S2 pasa 14:43-14:55 UTC sobre Chile)

### Predicción de pasadas
- Empírica: 1.526 obs analizadas, ciclo 10 días exacto por satélite
- Combinada: Villarrica 2.3d / Lascar 4.6d / Hudson 4.1d / Melimoyu 2.3d
- Hora paso UTC-4: 10:43–10:55 (norte→sur, longitud W más oeste pasa después)
- 3 satélites activos: 2A (240 obs), 2B (639), 2C (647) — 2A subutilizado

### Bug latente Landsat 8 vs 9
- L8 TIRS-1 B11 tiene stray light residual 0.61 K (Barsi 2022)
- Recomendación: usar B10 monocanal de ambos, no mezclar L8+L9 sin distinguir sensor

### Sensores Sentinel-2 limitations
- NO tiene MIR 3.9 μm (que MODIS sí tiene) → algoritmos NTI no aplicables directamente
- Usar NHI Marchese 2019 como sustituto (SWIR-only): `(B12-B11)/(B12+B11)`

### Configuración descarga
- Buffer_km por volcán (no global): config_sentinel2.py:VOLCANES
- MAX_CLOUD_COVER=100 (todas las imágenes disponibles del catalog)
- Período retención: 60 días (auto-cleanup viejas)

### Documentos clave para próximos pasos
- `bibliografia/IMPLEMENTACION.md` — roadmap accionable con pseudocódigo
- `bibliografia/notas/01_MIROVA_MODVOLC.md` — fórmulas NHI/VRP listas
- `bibliografia/notas/03_Chile_Andes.md` — pipeline VOLCANOMS UCN reusable
