# Proyecto Colaborativo – Mundial 2026 (Grupo 21)

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · Curso 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Análisis resumen del Mundial 2026 en cuatro bloques:

1. Limpieza y tratamiento de los datasets de partidos, eventos y jugadores.
2. Tres análisis visuales con Plotly y Streamlit.
3. Un cuadro de mando por selección en Power BI.
4. Datos complementarios obtenidos vía API (football-data.org y OpenStreetMap).

El enunciado completo está en [`docs/Enunciado_Proyecto_Colaborativo_v5.pdf`](docs/Enunciado_Proyecto_Colaborativo_v5.pdf) y la correspondencia entre cada requisito y el código que lo cumple, en [`REQUISITOS.md`](REQUISITOS.md).

## Estructura del repositorio

| Bloque | Archivo | Contenido |
|---|---|---|
| 1 | `bloque1.py` | Importación, exploración, limpieza, fechas con regex, imputación y exportación |
| 1 | `main.py` | Punto de entrada del Bloque 1 (equivale a `python bloque1.py`) |
| 1 | `*.csv` | Datasets originales (no se modifican) |
| 1 | `partidosWC26.xlsx`, `eventosWC26.xlsx`, `jugadoresWC2026.xlsx` | Datasets limpios (salida del Bloque 1 y entrada de los bloques 2, 3 y 4) |
| 2 | `bloque2.py` | Dashboard de Streamlit con los 8 ejercicios |
| 2 | `Bloque2_Mateo_Rattazzi_Guillermo_Seisdedos.pdf` | Presentación con los gráficos y las conclusiones |
| 2 | `bloque 2 capturas/` | Capturas del dashboard |
| 3 | `Proyecto_Colaborativo_Bloque_3_Mateo_Rattazzi_Guillermo_Seisdedos.pbix` | Cuadro de mando de Power BI |
| 4 | `bloque4.py` | Extracción vía API (ejercicios 2-6) y dashboard (ejercicios 3, 4 y 7) |
| 4 | `jugadores_api_WC26.xlsx`, `jugadores_ligas_api.xlsx` | Jugadores del Mundial y de las 5 grandes ligas (football-data.org) |
| 4 | `estadiosWC26.xlsx`, `estadiosWC26_coordenadas.xlsx` | Estadios del Mundial y sus coordenadas (OpenStreetMap) |
| – | `token.env.example` | Plantilla para el token de la API |
| – | `requirements.txt` | Dependencias con versión fija |
| – | `docs/` | Enunciado del proyecto |

Todos los Excel generados están en el repositorio, así que cada bloque se puede ejecutar por separado y sin llamar a las APIs.

## Instalación

Requiere Python 3.11 o superior (probado con Python 3.13). Desde la raíz del repositorio:

```bash
python3 -m venv .venv
source .venv/bin/activate          # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Todos los comandos siguientes se ejecutan desde la raíz del repositorio con el entorno activado. Los scripts usan rutas relativas a su propia carpeta, así que también funcionan desde otra carpeta.

## Bloque 1 – Limpieza de datos

```bash
python main.py
```

Muestra la exploración inicial de los 9 CSV, explica cada paso de la limpieza con su resultado y genera los tres Excel limpios:

- **Creación** de `partidos` (13 columnas), `eventos` (5) y `jugadores` (15) con los nombres, índices y tipos del enunciado.
- **Limpieza:**
  - Partidos y eventos duplicados.
  - Filas vacías.
  - `prorroga` (`AET` o penaltis).
  - Penaltis de la tanda multiplicados por 10.
  - Nombres mal codificados o truncados.
  - `Review VAR` / `VAR Review`.
  - Minutos anómalos (negativos, mayores de 121 o fuera de la duración del partido).
  - Eventos incoherentes.
  - Calificaciones y valores de mercado 0.
- **Fechas:** se reconstruyen con una expresión regular por cada uno de los 11 formatos que aparecen. Se guardan como fecha, con formato de celda `dd/mmmm/aa`.
- **Imputación:**
  - `valor_mercado`: media de la selección.
  - `calificacion_media`: regresión lineal, con un modelo para porteros y otro para jugadores de campo.
  - `minuto_evento`: interpolación lineal dentro de cada partido.

## Bloque 2 – Dashboard con Streamlit

```bash
streamlit run bloque2.py
```

Tres pestañas con los ocho ejercicios:

- **Ventanas de partidos:**
  - Eventos de un partido.
  - Mapa de calor por intervalos de 15 minutos, filtrable por tipo de evento y ronda.
  - Eventos a favor y en contra de cada selección.
- **Rendimiento de jugadores:**
  - Valor de mercado frente a calificación media, con correlación.
  - Top 15 según una métrica por minuto o la métrica agregada, con su ranking de valor.
  - Burbujas de minutos, calificación y valor.
- **Impacto arbitral:**
  - Tarjetas por partido y ronda.
  - Índice de Intervención Arbitral por árbitro, filtrable por ronda y selección.

Las conclusiones están en la presentación `Bloque2_Mateo_Rattazzi_Guillermo_Seisdedos.pdf`.

## Bloque 3 – Power BI

Abrir `Proyecto_Colaborativo_Bloque_3_Mateo_Rattazzi_Guillermo_Seisdedos.pbix` con Power BI Desktop. Usa los tres Excel del Bloque 1. Si se abre en otro ordenador, hay que apuntar los orígenes de datos a los Excel de la carpeta del repositorio (*Transformar datos → Configuración de origen de datos*) y pulsar *Actualizar*.

## Bloque 4 – APIs

1. **Ver las visualizaciones** (ejercicios 3, 4 y 7):

   ```bash
   streamlit run bloque4.py
   ```

   Tres pestañas, cada una con sus conclusiones calculadas a partir de los datos: fechas de nacimiento de los jugadores, jugadores de las 5 grandes ligas y mapa de estadios filtrable por ronda.

2. **Volver a extraer los datos** (opcional). Copiar la plantilla y poner el token de [football-data.org](https://www.football-data.org/client/register):

   ```bash
   cp token.env.example token.env     # y editar token.env
   python bloque4.py extraer
   ```

   `token.env` está en el `.gitignore` y nunca se sube al repositorio. También se puede definir la variable de entorno `FOOTBALL_DATA_TOKEN`. La extracción hace 6 llamadas a football-data.org y unas 16 a OpenStreetMap, y regenera los Excel del Bloque 4. Las respuestas se guardan en `cache/`: si se corta, al volver a ejecutarla continúa donde se quedó sin repetir llamadas.

3. **Ejercicio 6 de forma independiente**, con cualquier Excel que tenga una columna `estadio` (si no la tiene, se usa la primera columna):

   ```bash
   python bloque4.py estadios estadiosWC26.xlsx salida.xlsx
   ```

**APIs utilizadas** (el análisis completo de su documentación está en la cabecera de `bloque4.py`):

- **football-data.org (Opción 2 del enunciado).**
  - Se autentica con la cabecera `X-Auth-Token`. El plan gratuito permite 10 llamadas por minuto e incluye el Mundial (`WC`) y las 5 grandes ligas (`PD`, `PL`, `BL1`, `SA`, `FL1`).
  - `GET /v4/competitions/{código}/teams?season={año}` devuelve todas las plantillas de una competición en una sola llamada: con 6 llamadas se tienen todos los datos.
  - El `id` de cada jugador es el mismo en todas las competiciones y se usa para saber en qué liga juega cada jugador del Mundial.
- **OpenStreetMap.**
  - La API v0.6 no permite buscar por nombre, así que se usa Nominatim, su servicio de búsqueda oficial (`GET https://nominatim.openstreetmap.org/search?q=...&format=json`).
  - Se respeta su política de uso: User-Agent propio y como máximo una petición por segundo.

**Errores de red:** todas las peticiones tienen timeout y hasta 3 reintentos. Si un dato no se puede obtener, se marca como «No disponible» y el script continúa.

## Flujo de trabajo con Git

- Cada bloque se ha desarrollado en su propia rama (`bloque1`, `bloque2`, `bloque3`, `bloque4-api`), con commits de ambos integrantes.
- Los cambios se integran en `main` mediante merges, que quedan visibles en el historial (`git log --graph`).
- Las ramas de cada bloque contienen los archivos de ese bloque; `main` reúne el proyecto completo.
- Las credenciales (`token.env`), la caché de las APIs, los entornos virtuales y los archivos temporales están excluidos con `.gitignore`.
