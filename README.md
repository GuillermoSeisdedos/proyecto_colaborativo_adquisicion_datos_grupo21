# Proyecto Colaborativo – Mundial 2026 (Grupo 21) · Bloque 4

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Bloque 4 del proyecto: obtención de datos del Mundial 2026 mediante APIs (football-data.org y OpenStreetMap) y visualización de los resultados con Plotly y Streamlit.

## Estructura del repositorio

| Archivo | Contenido |
|---|---|
| `bloque4.py` | Código del bloque: extracción vía API (ejercicios 2-6) y visualizaciones (ejercicios 3, 4 y 7) |
| `partidosWC26.xlsx` | Partidos del Mundial obtenidos en el Bloque 1 (entrada para los estadios y el mapa) |
| `jugadores_api_WC26.xlsx` | Jugadores del Mundial con posición, fecha de nacimiento, liga y equipo (generado) |
| `estadiosWC26.xlsx` | Estadios del Mundial con ciudad y país (generado) |
| `estadiosWC26_coordenadas.xlsx` | Estadios con latitud y longitud obtenidas de OpenStreetMap (generado) |
| `requirements.txt` | Dependencias de Python |

Los Excel generados ya están incluidos, así que las visualizaciones se pueden ver sin volver a llamar a las APIs.

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecución

1. **Ver las visualizaciones** (ejercicios 3, 4 y 7):

   ```bash
   streamlit run bloque4.py
   ```

   La aplicación tiene tres pestañas: fechas de nacimiento de los jugadores, jugadores de las 5 grandes ligas y mapa de estadios filtrable por ronda. Cada una incluye sus conclusiones.

2. **Volver a extraer los datos** (opcional). Crear el archivo `token.env` en la raíz del repositorio con el token de [football-data.org](https://www.football-data.org/client/register):

   ```
   FOOTBALL_DATA_TOKEN=tu_token
   ```

   Este archivo está en el `.gitignore` y no se sube al repositorio. Después:

   ```bash
   python bloque4.py extraer
   ```

   Regenera `jugadores_api_WC26.xlsx`, `estadiosWC26.xlsx` y `estadiosWC26_coordenadas.xlsx`. Las respuestas de football-data.org se guardan en `cache/` para no repetir llamadas.

3. **Ejercicio 6 de forma independiente**, con cualquier Excel que tenga una columna `estadio` (si no la tiene, se usa la primera columna):

   ```bash
   python bloque4.py estadios estadios.xlsx salida.xlsx
   ```

   Si no se indica el archivo de salida, se guarda en `estadiosWC26_coordenadas.xlsx`.

## APIs utilizadas

**football-data.org (Opción 2 del enunciado).** Autenticación con la cabecera `X-Auth-Token`; el plan gratuito permite 10 llamadas por minuto e incluye el Mundial (`WC`) y las 5 grandes ligas (`PD`, `PL`, `BL1`, `SA`, `FL1`). Se usa `GET /v4/competitions/{codigo}/teams?season={año}`, que devuelve todos los equipos de la competición con sus plantillas. Con una llamada por competición (6 en total) se obtienen todos los jugadores: el Mundial de 2026 y las ligas de la temporada 2025/26. Como el `id` de cada jugador es el mismo en todas las competiciones, se usa para saber en qué liga y equipo juega cada jugador del Mundial. El límite de llamadas se controla con las cabeceras `X-Requests-Available-Minute` y `X-RequestCounter-Reset`.

**OpenStreetMap.** La API v0.6 solo permite consultar elementos por identificador o por recuadro de coordenadas y no ofrece búsqueda por nombre. Para obtener la posición de un estadio a partir de su nombre se usa Nominatim, el servicio de búsqueda oficial de OpenStreetMap (`GET https://nominatim.openstreetmap.org/search?q=...&format=json`), respetando su política de uso (User-Agent propio y máximo una petición por segundo).

## Flujo de trabajo con Git

El bloque se ha desarrollado en la rama `bloque4-api` y se integra en `main` mediante merge, con commits de ambos integrantes.
