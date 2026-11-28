# Proyecto Colaborativo – Mundial 2026 (Grupo 21) · Bloque 1

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Bloque 1 del proyecto: importación, exploración, limpieza e imputación de los datasets originales del Mundial 2026, y exportación de tres datasets limpios (partidos, eventos y jugadores) que se usan en el resto de bloques.

## Estructura del repositorio

| Archivo | Contenido |
|---|---|
| `bloque1.py` | Funciones de importación, exploración, creación, limpieza e imputación |
| `main.py` | Script principal: ejecuta el bloque y exporta los tres Excel |
| `2026match_lineups.csv`, `2026match_register.csv`, `2026nationalteams.csv`, `2026player_stats.csv`, `2026squads_and_players.csv`, `matches_mundial2026.csv`, `tournament_stages.csv`, `worldcup_venues.csv`, `index_referees.csv` | Datasets originales |
| `partidosWC26.xlsx` | Partidos del Mundial (resultado) |
| `eventosWC26.xlsx` | Eventos de cada partido (resultado) |
| `jugadoresWC2026.xlsx` | Jugadores con sus estadísticas (resultado) |

## Instalación

Requiere Python 3.12 o superior.

```bash
pip install pandas openpyxl scikit-learn
```

## Ejecución

```bash
python main.py
```

Muestra por pantalla la exploración inicial de cada dataset y genera `partidosWC26.xlsx`, `eventosWC26.xlsx` y `jugadoresWC2026.xlsx`. Los CSV originales tienen que estar en la misma carpeta que el código.

## Contenido del bloque

1. **Importación y exploración inicial** de los 9 CSV: dimensiones, tipos de datos, nulos, duplicados y estadísticas descriptivas (`exp_ini`).
2. **Creación de los tres DataFrames** a partir de los datasets originales, cruzándolos por sus identificadores:
   - `partidos`: fecha, marcador, penaltis, ronda, estadio, ciudad, país, selecciones, árbitro y prórroga.
   - `eventos`: minuto, partido, jugador, tipo de evento y selección.
   - `jugadores`: selección, club, posición, valor de mercado y estadísticas del torneo.
3. **Limpieza:** eliminación de duplicados exactos, de eventos con minutos imposibles (fuera de 0-121) y de partidos sin datos esenciales o con marcadores negativos. Los valores que faltan porque no ocurrieron (goles, tarjetas, penaltis…) pasan a 0, y el árbitro desconocido se marca como `"Desconocido"`.
4. **Valores anómalos:** revisión de los tipos de evento y corrección de fechas mal escritas en el dataset original.
5. **Formato de fechas** con expresiones regulares (`dd/mes/aaaa`).
6. **Imputación:**
   - `valor_mercado`: media de los jugadores de la misma selección.
   - `calificacion_media`: regresión lineal, con un modelo para porteros (paradas y goles concedidos) y otro para el resto (goles, asistencias y tarjetas).
   - `minuto_evento`: interpolación lineal dentro de cada partido.

## Flujo de trabajo con Git

El bloque se ha desarrollado en la rama `bloque1`, con commits de ambos integrantes, y se integra en `main` mediante merge.
