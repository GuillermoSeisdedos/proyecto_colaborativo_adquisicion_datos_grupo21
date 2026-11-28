# Proyecto Colaborativo – Mundial 2026 (Grupo 21) · Bloque 3

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Bloque 3 del proyecto: cuadro de mando en Power BI que resume la actuación de cada selección en el Mundial 2026 a partir de los datasets de partidos, eventos y jugadores obtenidos en el Bloque 1.

## Estructura del repositorio

| Archivo | Contenido |
|---|---|
| `Proyecto_Colaborativo_Bloque_3_Mateo_Rattazzi_Guillermo_Seisdedos.pbix` | Cuadro de mando de Power BI |
| `partidosWC26.xlsx` | Partidos del Mundial |
| `eventosWC26.xlsx` | Eventos de cada partido |
| `jugadoresWC26.xlsx` | Jugadores con sus estadísticas |

## Ejecución

Abrir el archivo `.pbix` con [Power BI Desktop](https://www.microsoft.com/es-es/power-platform/products/power-bi/desktop) (solo Windows).

El informe guarda los datos importados, así que se puede consultar sin los Excel. Para actualizar los datos con **Inicio → Actualizar**, Power BI busca los Excel en la ruta del ordenador donde se creó el informe. Si da error, hay que indicar la nueva ubicación en **Transformar datos → Configuración de origen de datos → Cambiar origen** para cada uno de los tres Excel.

## Contenido del cuadro de mando

El informe tiene una página, **Cuadro de Mando**, que se filtra con un selector de **Selección Nacional**. Para la selección elegida muestra:

- **Actuación en partidos:** victorias, empates y derrotas, en tarjetas y en un gráfico circular sobre el total de partidos.
- **Goles:** goles marcados frente a goles encajados.
- **Recorrido en el torneo:** una tarjeta por ronda. En la fase de grupos, el balance y si pasa de fase; en las eliminatorias (dieciseisavos, octavos, cuartos, semifinales, tercer puesto y final), el marcador del partido.
- **Calificación media** de los jugadores de la selección.
- **Top goleadores** de la selección.
- **Plantilla:** jugadores con posición, partidos jugados, goles, asistencias (jugadores de campo) y goles encajados (porteros).

## Flujo de trabajo con Git

El bloque se ha desarrollado en la rama `bloque3` y se integra en `main`, que reúne el proyecto completo.
