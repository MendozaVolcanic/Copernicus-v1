# Cron externo del panel

## Por qué

Copernicus publica la imagen unas 4 h después del paso del satélite. Después el panel tarda en
enterarse, porque GitHub ejecuta unas 2 corridas al día de las 36 que declara `copernicus.yml`, y a
horas corridas. Un reloj externo hace la llamada a la hora justa.

Línea base, del 8-nov al 16-dic-2026 (744 imágenes, los 43 volcanes y sus vistas de detalle):

| Tramo | Mediana | p90 | Máximo |
|---|---|---|---|
| Paso a publicación (depende de Copernicus) | 4,2 h | 4,5 h | 9,1 h |
| Publicación a panel (lo que se corrige) | 4,5 h | 13,3 h | 19,5 h |
| Total | 10,1 h | 17,4 h | 23,8 h |

Simulando el vigilante sobre esas mismas publicaciones (con 17 min por descarga): de publicación a
panel, mediana 1,0 h y p90 1,3 h, con 0,8 descargas al día. Es una estimación: hay que medirla.

## Cómo funciona

`cron-job.org` dispara `vigilante.yml`, que consulta el catálogo gratis (0 PU) y lanza
`copernicus.yml` en modo `solo_si_hay_nuevas` sólo si:

1. ningún flujo del grupo `push-main` está corriendo o esperando;
2. la última descarga no falló en las últimas 2 h;
3. hay una tesela nueva que toca el recorte de algún volcán;
4. la última tesela útil lleva 30 min publicada (antes podría faltar la vecina y la imagen quedaría
   cortada para siempre, porque una fecha ya bajada no se repite).

El disparo manual de `copernicus.yml` sigue en modo `completo`: descarga siempre y gasta cuota. El
`schedule` de GitHub queda como respaldo.

## Pasos que hace Nicolás (después de fusionar)

### 1. Token en GitHub

Abrir https://github.com/settings/personal-access-tokens/new

- Nombre: `copernicus-cron-externo`
- Vencimiento: 90 días (anotar la fecha en `REGISTRO_CREDENCIALES.md`, fila 35)
- Resource owner: `MendozaVolcanic`
- Repository access: Only select repositories, sólo `Copernicus-v1`
- Permissions, Repository, **Actions: Read and write**. Nada más.

No reutilizar el token de VRP Chile ni pegar este en un chat o archivo.

### 2. Trabajo en cron-job.org

- Título: `Copernicus vigilante`
- URL: `https://api.github.com/repos/MendozaVolcanic/Copernicus-v1/actions/workflows/vigilante.yml/dispatches`
- Horario (Custom, zona **UTC**): `*/15 0-3,17-23 * * *`
- Advanced, método: `POST`
- Headers:
  - `Accept`: `application/vnd.github+json`
  - `Authorization`: `Bearer ` seguido del token
  - `X-GitHub-Api-Version`: `2022-11-28`
- Request body: `{"ref":"main"}`
- Notificaciones: activar el aviso cuando falla (así se nota si el token vence).

Guardar y apretar **Test run**: tiene que responder `204`.

## Verificar

```
gh run list -R MendozaVolcanic/Copernicus-v1 -w vigilante.yml -L 5
```

Cada corrida deja un aviso que dice si lanzó la descarga o por qué no. Para probar sin lanzar:

```
gh workflow run vigilante.yml -R MendozaVolcanic/Copernicus-v1 -f solo_probar=true
```

A la semana, comparar con la línea base (fechas de inicio y fin del período nuevo):

```
python scripts/medir_demora.py AAAA-MM-DD AAAA-MM-DD
```

## Si falla o vence el token

El panel vuelve a la demora de antes, sin perder imágenes: sigue el `schedule` de GitHub. Para
detenerlo, basta desactivar el trabajo en cron-job.org.
