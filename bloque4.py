"""
BLOQUE 4 - Proyecto Colaborativo Mundial 2026 (Grupo 21)
Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Complementamos los datasets del Bloque 1 con información obtenida vía API:
  - football-data.org (Opción 2 del enunciado): fechas de nacimiento de los
    jugadores del Mundial (ejercicio 3) y jugadores de las 5 Grandes Ligas
    (ejercicio 4).
  - OpenStreetMap: latitud y longitud de los estadios del Mundial
    (ejercicios 6 y 7).

USO
  1) Extraer y procesar los datos de las APIs (genera los Excel de salida):
         python bloque4.py extraer
  2) Ejercicio 6 por separado, partiendo de cualquier Excel con estadios:
         python bloque4.py estadios <excel_entrada.xlsx> [<excel_salida.xlsx>]
  3) Ver las visualizaciones (dashboard interactivo):
         streamlit run bloque4.py

El token de football-data.org se lee del archivo token.env
(FOOTBALL_DATA_TOKEN=...), que está en el .gitignore y no se sube al repo.

=============================================================================
EJERCICIO 2 - Análisis de la documentación de football-data.org
=============================================================================
Documentación: https://www.football-data.org/documentation/quickstart y
https://docs.football-data.org/general/v4/index.html
  - URL base: https://api.football-data.org/v4/
  - Autenticación: cabecera HTTP "X-Auth-Token" con el token recibido por
    correo al registrarse.
  - Plan gratuito: 10 llamadas por minuto y 12 competiciones, entre ellas el
    Mundial (WC) y las 5 Grandes Ligas: Premier League (PL), LaLiga (PD),
    Bundesliga (BL1), Serie A (SA) y Ligue 1 (FL1).
  - Endpoint utilizado: GET /v4/competitions/{codigo}/teams?season={año}
    Devuelve TODOS los equipos de una competición y, para cada uno, su
    plantilla ("squad") con id, name, position, dateOfBirth y nationality.
  - Eficiencia: con una única llamada por competición obtenemos todas las
    plantillas a la vez (6 llamadas en total: WC + 5 ligas), en lugar de una
    llamada por jugador (más de 1.200). Además, cada respuesta se guarda en la
    carpeta cache/ para no repetir llamadas si el script se vuelve a ejecutar.
  - Control del límite: se leen las cabeceras de cada respuesta
    X-Requests-Available-Minute (llamadas que quedan en el minuto) y
    X-RequestCounter-Reset (segundos hasta que se reinicia el contador).

=============================================================================
EJERCICIO 5 - Análisis de la documentación de OpenStreetMap
=============================================================================
Documentación: https://wiki.openstreetmap.org/wiki/API_v0.6
  - La API v0.6 permite leer elementos del mapa (nodos, vías, relaciones) por
    su identificador (/api/0.6/node/{id}, /way/{id}...) o descargar todos los
    elementos dentro de un recuadro de coordenadas (/api/0.6/map?bbox=...).
    No ofrece búsqueda por nombre, por lo que, partiendo únicamente del
    nombre del estadio, no puede devolver su posición.
  - Para buscar por nombre, OpenStreetMap ofrece su servicio oficial de
    búsqueda, Nominatim (https://nominatim.openstreetmap.org), documentado en
    https://nominatim.org/release-docs/latest/api/Search/ y enlazado desde la
    propia wiki de OSM. Trabaja sobre los mismos datos de OpenStreetMap.
  - Endpoint utilizado: GET /search?q={texto}&format=json&limit=1
    Devuelve "lat" y "lon" del resultado.
  - Política de uso: no requiere clave, pero exige identificarse con una
    cabecera User-Agent propia y no superar 1 petición por segundo.
"""

import json
import os
import sys
import time
import unicodedata
from difflib import get_close_matches

import pandas as pd
import plotly.express as px
import requests

# =============================================================================
# CONFIGURACIÓN
# =============================================================================

URL_FOOTBALL_DATA = "https://api.football-data.org/v4"
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "ProyectoMundial2026-Grupo21-ICAI (202515900@alu.comillas.edu)"

CARPETA_CACHE = "cache"

# Temporada de las ligas (2025/26 -> season=2025) y del Mundial
TEMPORADA_LIGAS = 2025
TEMPORADA_MUNDIAL = 2026

# Códigos de football-data.org de las 5 Grandes Ligas
GRANDES_LIGAS = {
    "PD": "LaLiga (España)",
    "PL": "Premier League (Inglaterra)",
    "BL1": "Bundesliga (Alemania)",
    "SA": "Serie A (Italia)",
    "FL1": "Ligue 1 (Francia)",
}
OTRAS_LIGAS = "Otras ligas"

# Datos de Mundiales anteriores proporcionados en el enunciado
MUNDIALES_PREVIOS = pd.DataFrame({
    "mundial": ["2018", "2022"],
    "jugadores_totales": [736, 831],
    "jugadores_grandes_ligas": [385, 417],
})

# Archivos de entrada (Bloque 1) y de salida (Bloque 4)
EXCEL_JUGADORES = "jugadoresWC2026.xlsx"
EXCEL_PARTIDOS = "partidosWC26.xlsx"
EXCEL_JUGADORES_API = "jugadores_api_WC26.xlsx"
EXCEL_ESTADIOS = "estadiosWC26.xlsx"
EXCEL_ESTADIOS_COORD = "estadiosWC26_coordenadas.xlsx"

RONDAS = ["Group Stage", "Round of 32", "Round of 16", "Quarter-finals",
          "Semi-finals", "Third-place match", "Final"]

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]

# Algunas selecciones aparecen con un nombre distinto en la API y en nuestros
# datos; los unificamos para poder comparar selección y nacionalidad.
ALIAS_SELECCIONES = {
    "united states": "usa",
    "korea republic": "south korea",
    "iran": "ir iran",
    "turkey": "turkiye",
    "ivory coast": "cote d'ivoire",
    "dr congo": "congo dr",
    "congo dr": "congo dr",
    "czech republic": "czechia",
    "cape verde": "cabo verde",
    "cape verde islands": "cabo verde",
    "bosnia-herzegovina": "bosnia and herzegovina",
}


# =============================================================================
# FUNCIONES AUXILIARES
# =============================================================================

def corregir_codificacion(texto):
    """Corrige los nombres mal codificados del dataset original.

    Algunos nombres aparecen como 'JosŽ Raœl Rangel' en lugar de
    'José Raúl Rangel' (texto en Mac Roman leído como Windows-1252).
    """
    texto = str(texto)
    try:
        return texto.encode("cp1252").decode("mac_roman")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


def normalizar(texto):
    """Pasa un texto a minúsculas, sin tildes ni signos, para poder comparar."""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = "".join(c if c.isalnum() or c == " " else " " for c in texto.lower())
    return " ".join(texto.split())


def normalizar_seleccion(nombre):
    """Normaliza el nombre de una selección o nacionalidad y aplica los alias."""
    nombre = normalizar(nombre).replace("cote d ivoire", "cote d'ivoire")
    return ALIAS_SELECCIONES.get(nombre, nombre)


def cargar_jugadores():
    """Carga los jugadores del Bloque 1 y corrige la codificación de los nombres."""
    jugadores = pd.read_excel(EXCEL_JUGADORES)
    jugadores["nombre_jugador"] = jugadores["nombre_jugador"].apply(corregir_codificacion)
    jugadores["clave_nombre"] = jugadores["nombre_jugador"].apply(normalizar)
    jugadores["clave_seleccion"] = jugadores["seleccion_nacional"].apply(normalizar_seleccion)
    return jugadores


# =============================================================================
# EXTRACCIÓN DE DATOS - API football-data.org
# =============================================================================

def leer_token():
    """Lee el token de football-data.org del archivo token.env."""
    try:
        from dotenv import load_dotenv
        load_dotenv("token.env")
    except ImportError:
        pass
    token = os.getenv("FOOTBALL_DATA_TOKEN")
    if not token:
        sys.exit("No se ha encontrado FOOTBALL_DATA_TOKEN en token.env")
    return token.strip().strip('"').strip("'")


def consultar_football_data(ruta, parametros, token):
    """Hace una petición GET a football-data.org guardando la respuesta en caché.

    Si la respuesta ya está en cache/, no se vuelve a llamar a la API.
    Respeta el límite del plan gratuito (10 llamadas por minuto).
    """
    os.makedirs(CARPETA_CACHE, exist_ok=True)
    nombre_cache = ruta.strip("/").replace("/", "_")
    for clave, valor in parametros.items():
        nombre_cache += "_" + clave + str(valor)
    archivo_cache = os.path.join(CARPETA_CACHE, nombre_cache + ".json")

    if os.path.exists(archivo_cache):
        with open(archivo_cache, encoding="utf-8") as f:
            return json.load(f)

    respuesta = requests.get(URL_FOOTBALL_DATA + ruta, params=parametros,
                             headers={"X-Auth-Token": token}, timeout=30)

    # Si superamos el límite por minuto, la API devuelve 429: esperamos los
    # segundos que indica la cabecera X-RequestCounter-Reset y repetimos
    if respuesta.status_code == 429:
        espera = int(respuesta.headers.get("X-RequestCounter-Reset", 60)) + 1
        print(f"  Límite de llamadas alcanzado, esperando {espera} segundos...")
        time.sleep(espera)
        respuesta = requests.get(URL_FOOTBALL_DATA + ruta, params=parametros,
                                 headers={"X-Auth-Token": token}, timeout=30)

    if respuesta.status_code != 200:
        sys.exit(f"Error {respuesta.status_code} en {ruta}: {respuesta.text[:300]}")

    datos = respuesta.json()
    with open(archivo_cache, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    # Control del límite (10 llamadas/minuto) con las cabeceras de la respuesta:
    # X-Requests-Available-Minute indica las llamadas que quedan en este minuto y
    # X-RequestCounter-Reset los segundos que faltan para que se reinicie el contador.
    disponibles = int(respuesta.headers.get("X-Requests-Available-Minute", 1))
    if disponibles == 0:
        espera = int(respuesta.headers.get("X-RequestCounter-Reset", 60)) + 1
        print(f"  Sin llamadas disponibles este minuto, esperando {espera} segundos...")
        time.sleep(espera)
    return datos


def plantillas_competicion(codigo, temporada, token):
    """Devuelve un DataFrame con todos los jugadores de una competición.

    Una única llamada a /competitions/{codigo}/teams trae todos los equipos
    con sus plantillas.
    """
    datos = consultar_football_data(f"/competitions/{codigo}/teams",
                                    {"season": temporada}, token)
    filas = []
    for equipo in datos.get("teams", []):
        for jugador in equipo.get("squad", []) or []:
            filas.append({
                "nombre_api": jugador.get("name"),
                "fecha_nacimiento": jugador.get("dateOfBirth"),
                "nacionalidad": jugador.get("nationality"),
                "posicion_api": jugador.get("position"),
                "equipo_api": equipo.get("name"),
                "competicion": codigo,
            })
    plantillas = pd.DataFrame(filas)
    print(f"  {codigo}: {len(datos.get('teams', []))} equipos, {len(plantillas)} jugadores")
    if plantillas.empty:
        print(f"  AVISO: la API no ha devuelto plantillas para {codigo}.")
    return plantillas


def emparejar(jugadores, api, columna_seleccion_api):
    """Empareja cada jugador del Bloque 1 con un jugador de la API.

    1) Coincidencia exacta del nombre normalizado (si hay varios jugadores con
       el mismo nombre, se elige el de la misma selección).
    2) Si no hay coincidencia exacta, se busca el nombre más parecido
       (difflib) entre los jugadores de la misma selección.
    Devuelve, para cada jugador, el índice de la fila de la API o None.
    """
    api = api.copy()
    api["clave_nombre"] = api["nombre_api"].apply(normalizar)
    api["clave_seleccion"] = api[columna_seleccion_api].apply(normalizar_seleccion)

    por_nombre = api.groupby("clave_nombre").groups
    por_seleccion = {sel: grupo for sel, grupo in api.groupby("clave_seleccion")}

    resultado = []
    for _, jugador in jugadores.iterrows():
        indice = None
        candidatos = por_nombre.get(jugador["clave_nombre"])
        if candidatos is not None:
            misma_sel = [i for i in candidatos
                         if api.loc[i, "clave_seleccion"] == jugador["clave_seleccion"]]
            indice = misma_sel[0] if misma_sel else candidatos[0]
        elif jugador["clave_seleccion"] in por_seleccion:
            grupo = por_seleccion[jugador["clave_seleccion"]]
            parecido = get_close_matches(jugador["clave_nombre"],
                                         grupo["clave_nombre"].tolist(), n=1, cutoff=0.8)
            if parecido:
                indice = grupo.index[grupo["clave_nombre"] == parecido[0]][0]
        resultado.append(indice)
    return resultado


def extraer_datos_jugadores(token):
    """Ejercicios 3 y 4: completa los jugadores del Bloque 1 con datos de la API.

    Añade a cada jugador:
      - fecha_nacimiento (de las plantillas del Mundial 2026)
      - liga_jugador (una de las 5 Grandes Ligas u "Otras ligas")
    """
    jugadores = cargar_jugadores()

    # --- Ejercicio 3: plantillas del Mundial 2026 (fechas de nacimiento) ---
    print("Consultando las plantillas del Mundial 2026...")
    mundial = plantillas_competicion("WC", TEMPORADA_MUNDIAL, token)
    if not mundial.empty:
        indices = emparejar(jugadores, mundial, "equipo_api")
        jugadores["fecha_nacimiento"] = [mundial.loc[i, "fecha_nacimiento"] if i is not None else None
                                         for i in indices]
    else:
        jugadores["fecha_nacimiento"] = None

    # --- Ejercicio 4: jugadores de las 5 Grandes Ligas ---
    print("Consultando las plantillas de las 5 Grandes Ligas...")
    ligas = pd.concat([plantillas_competicion(codigo, TEMPORADA_LIGAS, token)
                       for codigo in GRANDES_LIGAS], ignore_index=True)
    indices = emparejar(jugadores, ligas, "nacionalidad")
    jugadores["liga_jugador"] = [GRANDES_LIGAS[ligas.loc[i, "competicion"]] if i is not None else OTRAS_LIGAS
                                 for i in indices]
    jugadores["equipo_api"] = [ligas.loc[i, "equipo_api"] if i is not None else None for i in indices]

    # Si un jugador no estaba en las plantillas del Mundial pero sí en las de
    # su liga, aprovechamos esa fecha de nacimiento
    fechas_ligas = [ligas.loc[i, "fecha_nacimiento"] if i is not None else None for i in indices]
    jugadores["fecha_nacimiento"] = jugadores["fecha_nacimiento"].fillna(pd.Series(fechas_ligas))

    jugadores["fecha_nacimiento"] = pd.to_datetime(jugadores["fecha_nacimiento"], errors="coerce")

    # Indicamos los datos que no están disponibles
    sin_fecha = jugadores["fecha_nacimiento"].isna().sum()
    print(f"Jugadores sin fecha de nacimiento disponible: {sin_fecha} de {len(jugadores)}")
    print(f"Jugadores en las 5 Grandes Ligas: {(jugadores['liga_jugador'] != OTRAS_LIGAS).sum()}")

    jugadores = jugadores.drop(columns=["clave_nombre", "clave_seleccion"])
    jugadores.to_excel(EXCEL_JUGADORES_API, index=False)
    print(f"Guardado {EXCEL_JUGADORES_API}")
    return jugadores


# =============================================================================
# EJERCICIO 6 - Coordenadas de los estadios (OpenStreetMap / Nominatim)
# =============================================================================

def crear_excel_estadios():
    """Crea el Excel de entrada con los estadios del Mundial a partir del Bloque 1."""
    partidos = pd.read_excel(EXCEL_PARTIDOS)
    estadios = (partidos[["estadio", "ciudad_partido", "pais_partido"]]
                .drop_duplicates(subset="estadio").reset_index(drop=True))
    estadios.to_excel(EXCEL_ESTADIOS, index=False)
    print(f"Guardado {EXCEL_ESTADIOS} ({len(estadios)} estadios)")
    return EXCEL_ESTADIOS


def buscar_coordenadas(consulta):
    """Consulta Nominatim (OpenStreetMap) y devuelve (latitud, longitud) o (None, None)."""
    respuesta = requests.get(URL_NOMINATIM,
                             params={"q": consulta, "format": "json", "limit": 1},
                             headers={"User-Agent": USER_AGENT}, timeout=30)
    time.sleep(1)  # Política de uso: máximo 1 petición por segundo
    if respuesta.status_code != 200 or not respuesta.json():
        return None, None
    resultado = respuesta.json()[0]
    return float(resultado["lat"]), float(resultado["lon"])


def consultas_estadio(nombre, ciudad=None):
    """Genera las búsquedas a probar para un estadio, de más a menos precisa.

    Los nombres FIFA tienen la forma 'Ciudad Stadium (Nombre comercial)'; el
    nombre comercial (entre paréntesis) es el que aparece en OpenStreetMap.
    """
    nombre = str(nombre)
    consultas = []
    if "(" in nombre and ")" in nombre:
        comercial = nombre[nombre.index("(") + 1:nombre.index(")")]
        if ciudad:
            consultas.append(f"{comercial}, {ciudad}")
        consultas.append(comercial)
    consultas.append(nombre)
    return consultas


def coordenadas_estadios(excel_entrada, excel_salida=EXCEL_ESTADIOS_COORD):
    """Ejercicio 6: a partir de un Excel con nombres de estadios, añade latitud y longitud.

    El Excel debe tener una columna 'estadio' (o, si no, se usa la primera
    columna). Si tiene una columna de ciudad, se usa para afinar la búsqueda.
    """
    estadios = pd.read_excel(excel_entrada)
    col_estadio = "estadio" if "estadio" in estadios.columns else estadios.columns[0]
    col_ciudad = next((c for c in ["ciudad_partido", "ciudad", "city"] if c in estadios.columns), None)

    latitudes, longitudes = [], []
    for _, fila in estadios.iterrows():
        ciudad = fila[col_ciudad] if col_ciudad else None
        lat, lon = None, None
        for consulta in consultas_estadio(fila[col_estadio], ciudad):
            lat, lon = buscar_coordenadas(consulta)
            if lat is not None:
                break
        print(f"  {fila[col_estadio]}: {lat}, {lon}" if lat is not None
              else f"  {fila[col_estadio]}: no encontrado")
        latitudes.append(lat)
        longitudes.append(lon)

    estadios["latitud"] = latitudes
    estadios["longitud"] = longitudes
    estadios.to_excel(excel_salida, index=False)
    print(f"Guardado {excel_salida}")
    return estadios


# =============================================================================
# PROCESAMIENTO PARA LAS VISUALIZACIONES
# =============================================================================

def distribucion_nacimientos(jugadores):
    """Ejercicio 3: número y porcentaje de jugadores nacidos en cada mes y trimestre."""
    fechas = jugadores["fecha_nacimiento"].dropna()
    por_mes = (fechas.dt.month.value_counts().reindex(range(1, 13), fill_value=0)
               .rename_axis("mes").reset_index(name="jugadores"))
    por_mes["nombre_mes"] = MESES
    por_mes["porcentaje"] = 100 * por_mes["jugadores"] / por_mes["jugadores"].sum()

    por_trimestre = (fechas.dt.quarter.value_counts().reindex(range(1, 5), fill_value=0)
                     .rename_axis("trimestre").reset_index(name="jugadores"))
    por_trimestre["nombre_trimestre"] = ["T1 (ene-mar)", "T2 (abr-jun)",
                                         "T3 (jul-sep)", "T4 (oct-dic)"]
    por_trimestre["porcentaje"] = 100 * por_trimestre["jugadores"] / por_trimestre["jugadores"].sum()
    return por_mes, por_trimestre


def resumen_ligas(jugadores):
    """Ejercicio 4: jugadores por liga, por selección y comparación con 2018 y 2022."""
    por_liga = (jugadores["liga_jugador"].value_counts()
                .rename_axis("liga").reset_index(name="jugadores"))

    por_seleccion = (jugadores.groupby(["seleccion_nacional", "liga_jugador"]).size()
                     .reset_index(name="jugadores"))
    por_seleccion["porcentaje"] = (100 * por_seleccion["jugadores"] /
                                   por_seleccion.groupby("seleccion_nacional")["jugadores"].transform("sum"))

    comparacion = MUNDIALES_PREVIOS.copy()
    comparacion.loc[len(comparacion)] = ["2026", len(jugadores),
                                         int((jugadores["liga_jugador"] != OTRAS_LIGAS).sum())]
    comparacion["porcentaje_grandes_ligas"] = (100 * comparacion["jugadores_grandes_ligas"] /
                                               comparacion["jugadores_totales"])
    return por_liga, por_seleccion, comparacion


def datos_mapa(partidos, estadios, ronda):
    """Ejercicio 7: partidos jugados y goles marcados en cada estadio para una ronda."""
    partidos = partidos.copy()
    partidos["ronda"] = partidos["ronda"].str.strip()
    if ronda != "Todas":
        partidos = partidos[partidos["ronda"] == ronda]
    partidos["goles"] = partidos["marcador_local"] + partidos["marcador_visitante"]

    resumen = (partidos.groupby("estadio")
               .agg(partidos_jugados=("index_partido", "count"), goles_marcados=("goles", "sum"))
               .reset_index())
    return resumen.merge(estadios[["estadio", "ciudad_partido", "latitud", "longitud"]],
                         on="estadio", how="inner")


# =============================================================================
# DASHBOARD (streamlit run bloque4.py)
# =============================================================================

def dashboard():
    import streamlit as st

    st.set_page_config(page_title="Mundial 2026 - Bloque 4", layout="wide")
    st.title("Análisis del Mundial 2026 - Bloque 4")

    faltan = [f for f in [EXCEL_JUGADORES_API, EXCEL_ESTADIOS_COORD] if not os.path.exists(f)]
    if faltan:
        st.error(f"Faltan los archivos {', '.join(faltan)}. Ejecuta antes: python bloque4.py extraer")
        st.stop()

    jugadores = pd.read_excel(EXCEL_JUGADORES_API)
    jugadores["fecha_nacimiento"] = pd.to_datetime(jugadores["fecha_nacimiento"], errors="coerce")
    partidos = pd.read_excel(EXCEL_PARTIDOS)
    estadios = pd.read_excel(EXCEL_ESTADIOS_COORD)

    pestana1, pestana2, pestana3 = st.tabs(["Fechas de nacimiento",
                                            "5 Grandes Ligas",
                                            "Mapa de estadios"])

    # ---------------------------------------------------------------- Ejercicio 3
    with pestana1:
        st.header("3. Distribución de la fecha de nacimiento")
        con_fecha = jugadores["fecha_nacimiento"].notna().sum()
        st.caption(f"Jugadores con fecha de nacimiento disponible: {con_fecha} de {len(jugadores)}")

        por_mes, por_trimestre = distribucion_nacimientos(jugadores)
        agrupacion = st.radio("Agrupar por", ["Mes", "Trimestre"], horizontal=True)

        if agrupacion == "Mes":
            fig = px.bar(por_mes, x="nombre_mes", y="porcentaje", text="jugadores",
                         labels={"nombre_mes": "Mes de nacimiento", "porcentaje": "% de jugadores"},
                         title="Jugadores del Mundial 2026 por mes de nacimiento")
            referencia = 100 / 12
        else:
            fig = px.bar(por_trimestre, x="nombre_trimestre", y="porcentaje", text="jugadores",
                         labels={"nombre_trimestre": "Trimestre de nacimiento", "porcentaje": "% de jugadores"},
                         title="Jugadores del Mundial 2026 por trimestre de nacimiento")
            referencia = 25
        fig.add_hline(y=referencia, line_dash="dash",
                      annotation_text=f"Reparto uniforme ({referencia:.1f} %)")
        st.plotly_chart(fig)

        primer_semestre = por_trimestre.loc[:1, "porcentaje"].sum()
        st.markdown(f"El **{por_trimestre.loc[0, 'porcentaje']:.1f} %** de los jugadores nació en el "
                    f"primer trimestre del año y el **{por_trimestre.loc[3, 'porcentaje']:.1f} %** en el "
                    f"último (si no hubiera efecto, serían un 25 % cada uno). En el primer semestre "
                    f"nació el **{primer_semestre:.1f} %**.")

        por_posicion = (jugadores.dropna(subset=["fecha_nacimiento"])
                        .assign(trimestre=lambda d: "T" + d["fecha_nacimiento"].dt.quarter.astype(str))
                        .groupby(["posicion", "trimestre"]).size().reset_index(name="jugadores"))
        por_posicion["porcentaje"] = (100 * por_posicion["jugadores"] /
                                      por_posicion.groupby("posicion")["jugadores"].transform("sum"))
        fig = px.bar(por_posicion, x="posicion", y="porcentaje", color="trimestre", barmode="group",
                     labels={"posicion": "Posición", "porcentaje": "% de jugadores de la posición"},
                     title="Trimestre de nacimiento según la posición")
        st.plotly_chart(fig)

    # ---------------------------------------------------------------- Ejercicio 4
    with pestana2:
        st.header("4. Jugadores de las 5 Grandes Ligas en el Mundial 2026")
        por_liga, por_seleccion, comparacion = resumen_ligas(jugadores)
        total_grandes = int((jugadores["liga_jugador"] != OTRAS_LIGAS).sum())
        st.markdown(f"**{total_grandes}** de los **{len(jugadores)}** jugadores del Mundial "
                    f"({100 * total_grandes / len(jugadores):.1f} %) juegan en una de las 5 Grandes Ligas.")

        fig = px.bar(por_liga[por_liga["liga"] != OTRAS_LIGAS], x="liga", y="jugadores", text="jugadores",
                     labels={"liga": "Liga", "jugadores": "Jugadores en el Mundial"},
                     title="Ligas más representadas en el Mundial 2026")
        st.plotly_chart(fig)

        orden_ligas = list(GRANDES_LIGAS.values()) + [OTRAS_LIGAS]
        orden_selecciones = (por_seleccion[por_seleccion["liga_jugador"] != OTRAS_LIGAS]
                             .groupby("seleccion_nacional")["porcentaje"].sum()
                             .reindex(jugadores["seleccion_nacional"].unique(), fill_value=0)
                             .sort_values().index.tolist())
        fig = px.bar(por_seleccion, x="porcentaje", y="seleccion_nacional", color="liga_jugador",
                     orientation="h", hover_data=["jugadores"],
                     category_orders={"liga_jugador": orden_ligas, "seleccion_nacional": orden_selecciones},
                     labels={"porcentaje": "% de la convocatoria", "seleccion_nacional": "Selección",
                             "liga_jugador": "Liga"},
                     title="Distribución de los jugadores de cada selección por liga")
        fig.update_layout(height=1100)
        st.plotly_chart(fig)

        fig = px.bar(comparacion, x="mundial", y="porcentaje_grandes_ligas",
                     text=comparacion["porcentaje_grandes_ligas"].round(1).astype(str) + " %",
                     hover_data=["jugadores_totales", "jugadores_grandes_ligas"],
                     labels={"mundial": "Mundial", "porcentaje_grandes_ligas": "% jugadores en las 5 Grandes Ligas"},
                     title="Peso de las 5 Grandes Ligas en los últimos Mundiales")
        st.plotly_chart(fig)
        st.dataframe(comparacion, hide_index=True)

    # ---------------------------------------------------------------- Ejercicio 7
    with pestana3:
        st.header("7. Estadios del Mundial 2026")
        ronda = st.selectbox("Ronda", ["Todas"] + RONDAS)
        mapa = datos_mapa(partidos, estadios, ronda)

        if mapa.empty:
            st.warning("No hay partidos para esta ronda.")
        else:
            fig = px.scatter_geo(mapa, lat="latitud", lon="longitud", size="partidos_jugados",
                                 color="goles_marcados", hover_name="estadio",
                                 hover_data={"ciudad_partido": True, "partidos_jugados": True,
                                             "goles_marcados": True, "latitud": False, "longitud": False},
                                 scope="north america", projection="natural earth", size_max=40,
                                 color_continuous_scale="Viridis",
                                 labels={"partidos_jugados": "Partidos", "goles_marcados": "Goles",
                                         "ciudad_partido": "Ciudad"},
                                 title=f"Partidos y goles por estadio ({ronda})")
            fig.update_geos(showcountries=True, showsubunits=True)
            fig.update_layout(height=650)
            st.plotly_chart(fig)
            st.dataframe(mapa.sort_values("partidos_jugados", ascending=False), hide_index=True)


# =============================================================================
# EJECUCIÓN
# =============================================================================

def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "extraer":
        token = leer_token()
        extraer_datos_jugadores(token)
        print("Buscando las coordenadas de los estadios (OpenStreetMap)...")
        coordenadas_estadios(crear_excel_estadios())
        print("Listo. Para ver los gráficos: streamlit run bloque4.py")
    elif len(sys.argv) >= 3 and sys.argv[1] == "estadios":
        salida = sys.argv[3] if len(sys.argv) >= 4 else EXCEL_ESTADIOS_COORD
        coordenadas_estadios(sys.argv[2], salida)
    else:
        print(__doc__.split("=" * 77)[0])


def ejecutando_con_streamlit():
    try:
        from streamlit.runtime import exists
        return exists()
    except ImportError:
        return False


if ejecutando_con_streamlit():
    dashboard()
elif __name__ == "__main__":
    main()
