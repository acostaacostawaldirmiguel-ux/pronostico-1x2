# Pronóstico 1X2
App de probabilidades de fútbol (5 grandes ligas). `app/` es la página publicada; `app/datos.json` son los parámetros del modelo.

- `python3 exportar.py --descargar` baja resultados y calendario nuevos, reajusta y regenera `app/datos.json`.
- `python3 prueba2.py` valida en 2025/26 y 2026/27 (genera `prueba2.json`).

Modelo: Poisson de Dixon-Coles. Objetivo por partido: 90 % goles implícitos en cuotas de cierre de partidos ya jugados, 10 % goles/xG.
Vida media 20 días y ajuste de favoritos c=1,1, elegidos con 2024/25 en `mejora.py`; validado en 2025/26 y 2026/27 con `prueba2.py`.
`prueba.py` es el modelo inicial (52,4 %), se conserva como referencia. Datos: football-data.co.uk y fixturedownload.com. Requiere Python 3 y numpy.

## Latinoamérica y Android
- `latam.py` descarga 11 ligas (ESPN) y empareja cuotas de cierre de ARG, BRA y MEX. `prueba_lat.py` elige la configuración con 2025 y valida con 2026 (`prueba_lat.json`). `exportar.py` las incluye; si ESPN falla, conserva las publicadas.
- `android/` es la app Android y `play/GUIA.md` explica cómo publicarla.
- `prueba_mejor.py` mide el apartado "Mejor opción". `.github/workflows/datos.yml` actualiza `app/datos.json` los lunes y jueves; la app Android lo lee de aquí.

## Cuotas con valor
`valor.py` aplica a los próximos partidos (football-data.co.uk/fixtures.csv) la regla elegida en `estudio/`: probabilidad > 50 % (85 % cuota media sin margen + 15 % modelo), cuota máxima entre 1,60 y 2,05 y por encima de la justa. Para repetir el estudio: `mkdir -p estudio/datos`, copia `modelo.py` en `estudio/` y ejecuta allí `baja.py`, `gen.py`, `busca.py` y `ver.py`.

## Córners, remates, tarjetas y jugadores
`fichas.py` guarda en `jugadores/` la ficha de cada partido (ESPN) y solo baja los que faltan. `estadisticas.py` es el modelo por equipo y `plantillas.py` el de jugadores. Las pruebas son `prueba_est.py`, `prueba_est_lat.py` (en ese orden) y `prueba_jug.py`; escriben los JSON que usa `exportar.py`. Sin estadísticas: Uruguay, Venezuela y Paraguay.
