# Publicar Pronóstico 1X2 en Google Play

## Antes de enviar: dos cosas que faltan
1. **Datos en línea.** Esta versión lleva los datos del 22/12/2026 dentro. Para que se actualice sola, `datos.json` debe estar en una dirección https pública: ponla en `datosUrl` de `android/gradle.properties` y recompila.
2. **Permiso sobre los datos.** football-data.co.uk, fixturedownload.com y sobre todo la API de ESPN (no documentada) no autorizan expresamente su uso en una app publicada. Para uso personal el riesgo es bajo; para publicar, pide permiso o contrata una API de fútbol con licencia comercial.

## Pasos
1. Crea la cuenta en https://play.google.com/console (pago único y verificación de identidad).
2. Crea la app: idioma español, tipo Aplicación, gratuita. Sube `pronostico-1x2.aab`.
3. Las cuentas personales creadas después del 13/11/2023 deben hacer una prueba cerrada con al menos 12 personas durante 14 días seguidos antes de publicar.
4. Rellena la ficha con los textos de abajo, `icono-512.png`, `grafico-1024x500.png` y las capturas.
5. Publica `privacidad.html` en una página web y pon su enlace.
6. Clasificación de contenido: declara que hace pronósticos deportivos, que muestra probabilidades y cuotas equivalentes, y que no permite apostar ni usa dinero real. Público objetivo: 18 años o más.
7. Seguridad de los datos: no recopila ni comparte datos.

## Normas que debes respetar
- No añadas anuncios ni enlaces de casas de apuestas: Google exige licencia para apostar con dinero real, y una app con anuncios de apuestas no puede incluir seguimiento de cuotas o resultados.
- No prometas ganancias en la ficha. Google puede rechazarla aunque cumplas todo.
Normas: https://support.google.com/googleplay/android-developer/answer/9877032

## Ficha
**Nombre:** Pronóstico 1X2
**Descripción breve:** Probabilidades de fútbol de 16 ligas, con su acierto real a la vista.
**Descripción completa:**
Pronóstico 1X2 calcula la probabilidad de cada resultado con un modelo estadístico y te enseña cuánto acierta de verdad.

- 5 ligas europeas y 11 latinoamericanas, de México a Argentina
- 1X2, doble oportunidad, goles, ambos marcan y marcador exacto; córners donde hay datos
- Comparador de equipos, también en campo neutral
- El mejor pronóstico de la semana y cuántas veces se cumple
- Sin registro, sin anuncios y sin apuestas

La app solo hace pronósticos: no permite apostar, no enlaza a casas de apuestas y no tiene anuncios. Son estimaciones, no garantías: en nuestras pruebas, seguir el modelo no dio beneficios. Solo para mayores de 18 años. Sin relación con ligas, clubes ni operadores.

## La clave de firma
`android/clave.jks` y `android/clave.properties` identifican tus versiones. Guárdalas en un lugar seguro y no las compartas.

## Recompilar
Sube `versionCode` en `android/app/build.gradle` y ejecuta `gradle bundleRelease assembleRelease` dentro de `android/`. Necesita JDK 17 o superior, Android SDK 36 y un archivo `local.properties` con `sdk.dir`.
