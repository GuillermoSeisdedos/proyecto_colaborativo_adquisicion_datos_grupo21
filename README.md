# Proyecto Colaborativo – Mundial 2026 (Grupo 21)

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Análisis resumen del Mundial 2026 a partir de los datasets de partidos, eventos y jugadores, complementados con datos obtenidos vía API.

## Estructura del repositorio

| Bloque | Archivos | Contenido |
|---|---|---|
| 1 | `bloque1.py`, `main.py` | Importación, limpieza, imputación y exportación de los datasets |
| 1 | `partidosWC26.xlsx`, `eventosWC26.xlsx`, `jugadoresWC2026.xlsx` | Resultados del Bloque 1 |
| 2 | `bloque2.py`, `Mundial2026_Bloque2.pdf`, `bloque 2 capturas/` | Tres análisis con Plotly y Streamlit y presentación |
| 3 | `*.pbix` | Cuadro de Mando en Power BI |
| 4 | `bloque4.py` | Datos vía API (football-data.org y OpenStreetMap) y visualizaciones |
| – | `*.csv`, enunciado `PROYECTO COLABORATIVO - v5.pdf` | Datasets originales y enunciado |

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecución

**Bloque 1** – genera los tres Excel a partir de los CSV originales:

```bash
python main.py
```

**Bloque 2** – dashboard con los tres análisis:

```bash
streamlit run bloque2.py
```

**Bloque 3** – abrir el archivo `.pbix` con Power BI Desktop (usa los Excel del Bloque 1).

**Bloque 4**

1. Crear el archivo `token.env` en la raíz del repositorio con el token de [football-data.org](https://www.football-data.org/client/register):

   ```
   FOOTBALL_DATA_TOKEN=tu_token
   ```

   Este archivo está en el `.gitignore` y no se sube al repositorio.

2. Extraer y procesar los datos de las APIs:

   ```bash
   python bloque4.py extraer
   ```

   Genera `jugadores_api_WC26.xlsx` (jugadores con fecha de nacimiento y liga), `estadiosWC26.xlsx` (estadios del Mundial) y `estadiosWC26_coordenadas.xlsx` (con latitud y longitud). Las respuestas de football-data.org se guardan en `cache/` para no repetir llamadas.

3. Ejercicio 6 de forma independiente, con cualquier Excel que tenga una columna de estadios:

   ```bash
   python bloque4.py estadios estadios.xlsx salida.xlsx
   ```

4. Ver las visualizaciones (ejercicios 3, 4 y 7):

   ```bash
   streamlit run bloque4.py
   ```

## Bloque 4 – APIs utilizadas

**football-data.org (Opción 2 del enunciado).** Autenticación con la cabecera `X-Auth-Token`; el plan gratuito permite 10 llamadas por minuto e incluye el Mundial (`WC`) y las 5 Grandes Ligas (`PD`, `PL`, `BL1`, `SA`, `FL1`). Se usa `GET /v4/competitions/{codigo}/teams?season={año}`, que devuelve todos los equipos de la competición con sus plantillas (nombre, fecha de nacimiento, nacionalidad). Con una llamada por competición (6 en total) se obtienen todos los jugadores necesarios.

**OpenStreetMap.** La API v0.6 solo permite consultar elementos por identificador o por recuadro de coordenadas y no ofrece búsqueda por nombre. Para obtener la posición de un estadio a partir de su nombre se usa Nominatim, el servicio de búsqueda oficial de OpenStreetMap (`GET https://nominatim.openstreetmap.org/search?q=...&format=json`), respetando su política de uso (User-Agent propio y máximo una petición por segundo).

## Flujo de trabajo con Git

Cada bloque se ha desarrollado en su propia rama (`bloque2`, `bloque4-api`, `bloque4-mapa`…) y se ha integrado en `main` mediante merges, con commits de ambos integrantes.
