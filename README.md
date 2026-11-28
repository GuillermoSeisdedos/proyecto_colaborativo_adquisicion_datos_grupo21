# Proyecto Colaborativo – Mundial 2026 (Grupo 21) · Bloque 2

Adquisición y Visualización de Datos · Grado IMAT · Comillas ICAI · 2026/27

**Integrantes:** Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Bloque 2 del proyecto: dashboard interactivo con Plotly y Streamlit que analiza los partidos, eventos y jugadores del Mundial 2026 a partir de los datasets limpios obtenidos en el Bloque 1.

## Estructura del repositorio

| Archivo | Contenido |
|---|---|
| `bloque2.py` | Dashboard de Streamlit con los tres análisis |
| `partidosWC26.xlsx` | Partidos del Mundial (resultado del Bloque 1) |
| `eventosWC26.xlsx` | Eventos de cada partido: goles, tarjetas, VAR… (resultado del Bloque 1) |
| `jugadoresWC2026.xlsx` | Jugadores con sus estadísticas y valor de mercado (resultado del Bloque 1) |
| `Bloque2_Mateo_Rattazzi_Guillermo_Seisdedos.pdf` | Presentación del bloque con los gráficos, resultados y conclusiones |

## Instalación

```bash
pip install pandas openpyxl plotly streamlit
```

## Ejecución

```bash
streamlit run bloque2.py
```

Los tres Excel tienen que estar en la misma carpeta que `bloque2.py`.

## Contenido del dashboard

El dashboard se organiza en tres pestañas, cada una con un análisis y sus gráficos interactivos:

**Ventanas de partidos**
1. Eventos de un partido: cronología de los eventos del partido elegido.
2. ¿En qué momentos ocurren más eventos?: distribución por minuto, filtrable por tipo de evento y ronda.
3. Eventos a favor y en contra de la selección elegida.

**Rendimiento de jugadores**

4. Valor de mercado frente a calificación media, con filtro por selección, partidos jugados o posición.
5. Top 15 jugadores según la métrica elegida.
6. Minutos, calificación media y valor de mercado por selección y posición.

**Impacto arbitral**

7. Distribución de tarjetas por ronda.
8. Índice de Intervención Arbitral, filtrable por ronda y selección, con los árbitros menos y más severos de cada selección.

## Flujo de trabajo con Git

El bloque se ha desarrollado en la rama `bloque2`, con commits de ambos integrantes, y se integra en `main` mediante merge.
