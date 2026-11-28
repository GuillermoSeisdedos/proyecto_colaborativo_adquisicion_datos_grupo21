# Proyecto Colaborativo – Mundial 2026 (Grupo 21)

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Análisis del Mundial 2026 a partir de los datasets de partidos, eventos y jugadores, complementados con datos obtenidos vía API.

## Estructura del repositorio

| Bloque | Archivos | Contenido |
|---|---|---|
| 1 | `bloque1.py`, `main.py` | Importación, exploración, limpieza, imputación y exportación de los datasets |
| 1 | `*.csv` | Datasets originales |
| 1 | `partidosWC26.xlsx`, `eventosWC26.xlsx`, `jugadoresWC2026.xlsx` | Datasets limpios (resultado del Bloque 1, entrada de los bloques 2, 3 y 4) |
| 2 | `bloque2.py`, `Mundial2026_Bloque2.pdf`, `bloque 2 capturas/` | Dashboard con Plotly y Streamlit, presentación y capturas |
| 3 | `*.pbix` | Cuadro de mando en Power BI |
| 4 | `bloque4.py` | Datos vía API (football-data.org y OpenStreetMap) y visualizaciones |
| 4 | `jugadores_api_WC26.xlsx`, `estadiosWC26.xlsx`, `estadiosWC26_coordenadas.xlsx` | Datos obtenidos de las APIs (resultado del Bloque 4) |
| – | `PROYECTO COLABORATIVO - v5.pdf` | Enunciado |

Todos los Excel generados están incluidos, así que cada bloque se puede ejecutar por separado.

## Instalación

Requiere Python 3.12 o superior.

```bash
pip install -r requirements.txt
```

## Bloque 1 – Limpieza de datos

```bash
python main.py
```

Muestra la exploración inicial de los 9 CSV y genera los tres Excel limpios:

- **Creación** de `partidos`, `eventos` y `jugadores` cruzando los datasets originales por sus identificadores.
- **Limpieza:** duplicados exactos, eventos con minutos imposibles (fuera de 0-121), partidos sin datos esenciales o con marcadores negativos, y fechas mal escritas en el dataset original.
- **Formato de fechas** con expresiones regulares (`dd/mes/aaaa`).
- **Imputación:** `valor_mercado` con la media de la selección, `calificacion_media` con regresión lineal (un modelo para porteros y otro para el resto) y `minuto_evento` con interpolación lineal dentro de cada partido.

## Bloque 2 – Dashboard con Streamlit

```bash
streamlit run bloque2.py
```

Tres pestañas con ocho análisis interactivos:

- **Ventanas de partidos:** eventos de un partido, momentos en los que ocurren más eventos y eventos a favor y en contra de cada selección.
- **Rendimiento de jugadores:** valor de mercado frente a calificación media, top 15 jugadores según una métrica, y minutos, calificación y valor de mercado.
- **Impacto arbitral:** distribución de tarjetas por ronda e Índice de Intervención Arbitral.

## Bloque 3 – Power BI

Abrir el archivo `.pbix` con Power BI Desktop. Usa los Excel del Bloque 1.

## Bloque 4 – APIs

1. **Ver las visualizaciones** (ejercicios 3, 4 y 7):

   ```bash
   streamlit run bloque4.py
   ```

   Tres pestañas: fechas de nacimiento de los jugadores, jugadores de las 5 grandes ligas y mapa de estadios filtrable por ronda, cada una con sus conclusiones.

2. **Volver a extraer los datos** (opcional). Crear `token.env` en la raíz del repositorio con el token de [football-data.org](https://www.football-data.org/client/register):

   ```
   FOOTBALL_DATA_TOKEN=tu_token
   ```

   Este archivo está en el `.gitignore` y no se sube al repositorio. Después:

   ```bash
   python bloque4.py extraer
   ```

   Regenera los tres Excel del Bloque 4. Las respuestas de football-data.org se guardan en `cache/` para no repetir llamadas.

3. **Ejercicio 6 de forma independiente**, con cualquier Excel que tenga una columna `estadio`:

   ```bash
   python bloque4.py estadios estadios.xlsx salida.xlsx
   ```

**APIs utilizadas:**

- **football-data.org (Opción 2 del enunciado).** Autenticación con la cabecera `X-Auth-Token`; el plan gratuito permite 10 llamadas por minuto e incluye el Mundial (`WC`) y las 5 grandes ligas (`PD`, `PL`, `BL1`, `SA`, `FL1`). Con `GET /v4/competitions/{codigo}/teams?season={año}` se obtienen las plantillas completas con una llamada por competición (6 en total). El `id` de cada jugador es el mismo en todas las competiciones, y se usa para saber en qué liga juega cada jugador del Mundial.
- **OpenStreetMap.** La API v0.6 no permite buscar por nombre, así que se usa Nominatim, su servicio de búsqueda oficial (`GET https://nominatim.openstreetmap.org/search?q=...&format=json`), respetando su política de uso (User-Agent propio y máximo una petición por segundo).

## Flujo de trabajo con Git

Cada bloque se ha desarrollado en su propia rama (`bloque1`, `bloque2`, `bloque4-api`), con commits de ambos integrantes. Las ramas de cada bloque contienen solo los archivos de ese bloque, y `main` reúne el proyecto completo.
