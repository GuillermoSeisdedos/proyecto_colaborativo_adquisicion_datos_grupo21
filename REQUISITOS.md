# Requisitos del enunciado (v5) y dónde se cumplen

Fuente: [`docs/Enunciado_Proyecto_Colaborativo_v5.pdf`](docs/Enunciado_Proyecto_Colaborativo_v5.pdf). La evidencia sale de ejecutar los scripts desde un clon limpio, con el entorno instalado desde `requirements.txt` (ver README).

Leyenda: ✅ cumplido · ⚠️ cumplido con una salvedad (explicada) · ❌ pendiente

## Bloque 1 – Recopilación, limpieza y tratamiento

| Apartado | Requisito (enunciado) | Archivo / función | Estado | Evidencia |
|---|---|---|---|---|
| 1 | Importar los CSV con Pandas y hacer una exploración inicial (contenido, formato, tamaño) | `bloque1.py` → `cargar_csv`, `exploracion_inicial` | ✅ | `python main.py` imprime tamaño, tipos, `head`, nulos, duplicados y `describe` de los 9 CSV |
| 2 | DataFrames `partidos`, `eventos` y `jugadores` solo con la información requerida | `crear_dataframes` | ✅ | Se construyen seleccionando solo las columnas necesarias |
| 3 | Columnas y etiquetas exactas, sin columnas adicionales, tipos correctos | `crear_dataframes`, `validar` | ✅ | `validar` comprueba con `assert` 13 / 5 / 15 columnas en el orden del enunciado, los índices `index_partido`, `index_evento` y `nombre_jugador`, fechas `datetime64` y enteros `int64` |
| 4 | Tratar duplicados, nulos y anómalos, justificando las medidas | `limpiar_partidos`, `limpiar_eventos`, `limpiar_jugadores` | ✅ | Cada medida se justifica en un comentario y se imprime cuántos registros afecta. Por ejemplo: 6 partidos duplicados, 20 eventos duplicados, 4 penaltis ×10, 18 calificaciones 0 |
| 4 | `prorroga` SI/NO | `crear_dataframes` | ✅ | 9 partidos con prórroga (5 `AET` y 4 por penaltis) |
| 5 | Excluir de `eventos` los minutos anómalos y los tipos de evento incoherentes, sin borrar los eventos sin minuto | `limpiar_eventos` | ✅ | Minutos >121: copias corruptas eliminadas. Minutos negativos: se imputan. Comprobación de tipos válidos, tandas solo en partidos con penaltis, minuto dentro de la duración del partido y asistencias con su gol. Los 43 eventos sin minuto se conservan |
| 6 | `fecha_partido` reconstruida con expresiones regulares y formato homogéneo | `PATRONES_FECHA`, `fecha_desde_texto`, `reconstruir_fechas` | ✅ | Los 11 formatos se identifican con regex y las 104 fechas quedan entre el 11/06 y el 19/07/2026. En Excel se guardan como fecha con el formato `dd/mmmm/yy` |
| 7 | `valor_mercado`: media de la misma selección | `imputar_valor_mercado` | ✅ | 91 imputados, 0 nulos después (`assert`) |
| 7 | `calificacion_media`: regresión con goles, asistencias, tarjetas, paradas y goles concedidos, distinguiendo porteros | `imputar_calificacion` | ✅ | Dos `LinearRegression` (porteros / campo) con el R² impreso. Resultado limitado a 0-10 y 0 nulos después |
| 7 | `minuto_evento`: interpolación con los eventos previos y posteriores del mismo partido | `imputar_minutos` | ✅ | Interpolación lineal agrupada por partido, minutos enteros y 0 nulos después |
| 8 | Exportar `partidosWC26.xlsx`, `eventosWC26.xlsx` y `jugadoresWC2026.xlsx` | `exportar` | ✅ | Archivos en la raíz con esos nombres exactos |
| – | Resultado: 104 partidos, sin datos adicionales | `validar` | ⚠️ | 104 × 13, 829 × 5 y 1248 × 15, sin nulos. Salvedad: el partido 8 tiene en `eventos` un gol menos que en el marcador; falta en el CSV original y no se puede reconstruir (documentado en `validar`) |

## Bloque 2 – Análisis visual (Plotly y Streamlit)

| Ej. | Requisito | `bloque2.py` | Estado | Evidencia |
|---|---|---|---|---|
| 1 | Barras con los eventos de un partido a escoger: tiempo en X, jugador y minuto visibles, leyenda por tipo | Análisis 1 – Ejercicio 1 | ✅ | Selector de los 104 partidos; tooltip con jugador, minuto y selección; leyenda por tipo |
| 2 | Mapa de calor de densidad de eventos, filtrable por tipo y ronda | Ejercicio 2 | ✅ | Filtros de tipo y ronda. El descuento (90+) y la prórroga van en columnas separadas, y hay una tabla de eventos por partido en cada parte |
| 3 | Gráfico circular por selección con eventos a favor y en contra | Ejercicio 3 | ✅ | Selector de las 48 selecciones, con cada categoría etiquetada a favor o en contra |
| 4 | Dispersión valor vs calificación (≥180 min), filtrable por selección, partidos o posición, y correlación | Análisis 2 – Ejercicio 4 | ✅ | 537 jugadores; correlación de Pearson 0,32 |
| 5 | Métricas por minuto, métrica agregada, top 15 y ranking de valor | Ejercicio 5 | ✅ | 6 métricas y una agregada ponderada (porteros y campo por separado), con etiqueta «Nº en valor» |
| 6 | Burbujas minutos / calificación / valor por selección y posición, con color para los goleadores | Ejercicio 6 | ✅ | Filtros de selección y posición; los goleadores en rojo |
| 7 | Box plot de tarjetas por partido y ronda, identificando el partido | Análisis 3 – Ejercicio 7 | ✅ | `points="all"` con el partido y el árbitro en el tooltip |
| 8 | Índice de Intervención Arbitral (amarilla 1, roja 3, VAR 1, gol 0,2) por árbitro con media, filtrable por ronda y selección | Ejercicio 8 | ✅ | Un punto por partido y un rombo con la media, filtros de ronda y selección, y tabla de árbitros más y menos severos por selección |
| – | Código separado por secciones y comentado | `bloque2.py` | ✅ | Cabecera con docstring y separadores por análisis y ejercicio |
| – | Sin errores con ningún filtro | – | ✅ | `streamlit.testing.AppTest`: todas las opciones de los 12 selectores y del slider, 0 excepciones |
| – | PowerPoint con gráficos y conclusiones | `Bloque2_Mateo_Rattazzi_Guillermo_Seisdedos.pdf` | ✅ | Presentación en el repositorio |

## Bloque 3 – Cuadro de mando en Power BI

| Ej. | Requisito | Archivo | Estado | Evidencia |
|---|---|---|---|---|
| 1-3 | Cuadro de mando con selector, Plantilla, Resumen Estadístico, Actuación Partidos y un visual adicional | `Proyecto_Colaborativo_Bloque_3_Mateo_Rattazzi_Guillermo_Seisdedos.pbix` | ⚠️ | El `.pbix` está en `main` y en la rama `bloque3`. Hay que actualizarlo en Power BI Desktop con los Excel corregidos del Bloque 1 (ver README) |

## Bloque 4 – APIs y Git

| Ej. | Requisito | `bloque4.py` | Estado | Evidencia |
|---|---|---|---|---|
| 1 | Git con ramas, commits e integración del código | Repositorio | ✅ | Ramas `bloque1`, `bloque2`, `bloque3` y `bloque4-api` fusionadas en `main` con merges visibles, con commits de los dos integrantes |
| 2 | Analizar la documentación de la API de jugadores | Cabecera de `bloque4.py` | ✅ | Comparación entre api-football y football-data, endpoints descartados y elegidos, estructura de la respuesta y límites |
| 3 | Distribución de fechas de nacimiento de los jugadores del Mundial, con gráfico y conclusiones | `extraer_jugadores`, `pestana_fechas` | ⚠️ | Barras por mes o trimestre frente al reparto uniforme, desglose por posición y conclusiones calculadas (28,8 % en el 1.er trimestre frente a 20,4 % en el 4.º). Salvedad: los datos de football-data son de la extracción del 27/11; no se ha podido repetir porque el token actual de `token.env` no es válido |
| 4 | Jugadores de las 5 grandes ligas: ligas más representadas, reparto por selección y comparación con 2018 y 2022 | `extraer_ligas`, `pestana_ligas` | ✅ | 485 de 1248 (38,9 %) frente a 52,3 % y 50,2 %; gráficos por liga, por selección y por Mundial |
| 5 | Analizar la documentación de OpenStreetMap | Cabecera de `bloque4.py` | ✅ | La API v0.6 no busca por nombre, así que se usa Nominatim (servicio oficial de OSM) con su política de uso |
| 6 | Script ejecutable que lee un Excel de estadios y obtiene latitud y longitud | `coordenadas_estadios` | ✅ | `python bloque4.py estadios estadiosWC26.xlsx salida.xlsx`: 16 de 16 estadios encontrados |
| 7 | Dashboard con el mapa de Norteamérica, burbuja por estadio (tamaño y color según partidos y goles) y selector de ronda | `pestana_mapa` | ✅ | `scatter_geo` con `scope="north america"`; tamaño = partidos y color = goles; selector de las 7 rondas |
| – | Minimizar llamadas, caché y reanudación | `llamar_api`, `buscar_coordenadas` | ✅ | 6 llamadas a football-data para todos los datos; caché en JSON por competición y en `cache/nominatim.json`. Con OpenStreetMap, la primera ejecución hizo 16 llamadas y la segunda 0, con un resultado idéntico |
| – | Errores de red y datos no disponibles | `peticion_get` | ✅ | Timeout, 3 reintentos y «No disponible» en vez de romper. Probado sin token, con token no válido (respuesta 400) y sin conexión: el script termina sin error y el mapa avisa de los estadios sin coordenadas |
| – | API key fuera del repositorio | `leer_token`, `.gitignore`, `token.env.example` | ✅ | `git log --all -- token.env` vacío |

## Instrucciones de entrega

| Requisito | Estado | Evidencia |
|---|---|---|
| Bloque 4: un `.py` ejecutable que extrae y procesa los datos de las APIs y genera las visualizaciones, formulado y comentado | ✅ | `bloque4.py` |
| Enlace al repositorio compartido con código, commits, ramas, integración y documentación de apoyo | ✅ | README, presentación del Bloque 2, `.pbix`, enunciado en `docs/` y este documento |
| Con el repositorio se deben poder ejecutar todos los scripts del proyecto | ✅ | Clon limpio + `pip install -r requirements.txt` + los comandos del README: los tres bloques se ejecutan sin errores |
