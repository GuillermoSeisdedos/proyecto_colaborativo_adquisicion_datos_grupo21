# BLOQUE 4 - Proyecto Mundial 2026 - Grupo 21
# Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

# =============================================================================
# EJERCICIO 2 - Analisis de la documentacion de la API de jugadores
# =============================================================================
#
# Por que football-data.org (Opcion 2) y no api-football.com (Opcion 1)
# ---------------------------------------------------------------------
# - api-football limita el plan gratis a 100 llamadas AL DIA. Su endpoint
#   /players?league=...&season=... devuelve los jugadores paginados de 20 en 20,
#   asi que solo para las 5 grandes ligas (unos 3.200 jugadores) harian falta
#   unas 160 llamadas: mas de un dia de cuota. Su endpoint /players/squads da
#   la plantilla completa de un equipo, pero con la edad y no con la fecha de
#   nacimiento, que es lo que necesitamos para el ejercicio 3.
# - football-data.org limita el plan gratis a 10 llamadas POR MINUTO (sin
#   limite diario) e incluye las 6 competiciones que necesitamos: el Mundial
#   (WC) y las 5 grandes ligas (PD, PL, BL1, SA y FL1).
#
# Autenticacion y limites
# -----------------------
# - URL base: https://api.football-data.org/v4
# - El token se manda en la cabecera "X-Auth-Token" (lo leemos de token.env,
#   que no se sube al repositorio).
# - Cada respuesta incluye las cabeceras "X-Requests-Available-Minute"
#   (llamadas que quedan en este minuto) y "X-RequestCounter-Reset" (segundos
#   hasta que se reinicia el contador). Si nos pasamos, la API responde con el
#   codigo 429. La funcion llamar_api usa esas cabeceras para esperar lo justo.
#
# Endpoints que valoramos
# -----------------------
# - GET /persons/{id}: datos de un jugador (fecha de nacimiento, equipo
#   actual...). Descartado: haria falta una llamada por jugador, unas 1.248
#   solo para el Mundial. A 10 por minuto serian mas de 2 horas.
# - GET /teams/{id}: un equipo con su plantilla. Descartado: una llamada por
#   equipo, 48 selecciones + 96 clubes = 144 llamadas (mas de 14 minutos).
# - GET /competitions/{codigo}/scorers: solo los maximos goleadores, no la
#   plantilla completa. No sirve.
# - GET /competitions/{codigo}/teams?season={año}: ELEGIDO. Devuelve TODOS
#   los equipos de la competicion con su plantilla completa en una sola
#   llamada. Con 6 llamadas (1 Mundial + 5 ligas) tenemos todos los datos, en
#   menos de un minuto y sin pasarnos del limite.
#
# Estructura de la respuesta de /competitions/{codigo}/teams
# ----------------------------------------------------------
#   {
#     "count": 48,
#     "competition": {"id", "name", "code", ...},
#     "season": {"id", "startDate", "endDate", ...},
#     "teams": [
#       {
#         "id", "name", "shortName", "tla", "venue", ...,
#         "squad": [
#           {"id", "name", "position", "dateOfBirth", "nationality"},
#           ...
#         ]
#       },
#       ...
#     ]
#   }
# - "position" puede ser Goalkeeper, Defence, Midfield u Offence. En algunas
#   plantillas aparece tambien el entrenador con otra posicion; lo filtramos.
# - En algun club "squad" puede venir vacio, asi que lo comprobamos.
# - El "id" de cada jugador es el mismo en todas las competiciones. Gracias a
#   eso podemos cruzar el Mundial con las ligas por id, sin depender de que
#   los nombres esten escritos igual.
# - La temporada 2025/26 de las ligas es season=2025 y el Mundial, season=2026.
#
# Ademas guardamos cada respuesta en la carpeta cache/ para no repetir
# llamadas: al volver a ejecutar el script el gasto es de 0 llamadas.
#
# =============================================================================
# EJERCICIO 5 - Analisis de la documentacion de OpenStreetMap
# =============================================================================
#
# API v0.6 (https://wiki.openstreetmap.org/wiki/API_v0.6)
# -------------------------------------------------------
# - No necesita usuario ni clave para leer datos.
# - Permite pedir elementos por su id (GET /api/0.6/node/{id}, /way/{id}...)
#   o todo lo que hay dentro de un recuadro de coordenadas
#   (GET /api/0.6/map?bbox=...). Esta pensada para editar el mapa.
# - NO permite buscar por nombre. Para encontrar un estadio con ella
#   tendriamos que saber de antemano su id o sus coordenadas, que es
#   justo lo que queremos averiguar.
#
# Nominatim (https://nominatim.org/release-docs/latest/api/Search/)
# ----------------------------------------------------------------
# - Es el buscador oficial de OpenStreetMap y trabaja sobre sus mismos datos.
#   Es el que usa la propia web de openstreetmap.org en su caja de busqueda.
# - GET https://nominatim.openstreetmap.org/search?q={texto}&format=json&limit=1
# - Devuelve una lista JSON con los lugares encontrados, ordenados por
#   relevancia. Cada uno tiene, entre otros campos:
#   "lat" y "lon" (como texto), "display_name", "osm_type" y "osm_id"
#   (el elemento de OpenStreetMap encontrado), "class", "type" y "boundingbox".
#   Si no encuentra nada devuelve una lista vacia.
# - Politica de uso: maximo 1 peticion por segundo, un User-Agent que
#   identifique la aplicacion y no hacer un uso masivo. Por eso ponemos un
#   User-Agent propio y esperamos 1 segundo despues de cada peticion.
#
# Como lo usamos (ejercicio 6)
# ----------------------------
# En nuestros datos el estadio aparece como "Mexico City Stadium (Estadio
# Azteca)": el nombre FIFA y, entre parentesis, el nombre real, que es el que
# aparece en OpenStreetMap. Buscamos primero "nombre real, ciudad", luego solo
# el nombre real y, si no encuentra nada, el texto completo.

#
# Gestion de errores y reanudacion
# --------------------------------
# - Todas las peticiones llevan timeout y se reintentan hasta 3 veces ante
#   errores de red, limite de llamadas (429) o errores del servidor (5xx).
#   Si aun asi fallan, el dato se marca como "No disponible" y el script sigue.
# - Las respuestas de football-data se guardan en cache/{codigo}_{temporada}.json
#   y las de Nominatim en cache/nominatim.json. Si el script se corta, al
#   volver a ejecutarlo continua donde se quedo sin repetir llamadas.
#
# Uso
# ---
#   streamlit run bloque4.py                          -> dashboard (ej. 3, 4 y 7)
#   python bloque4.py extraer                         -> extraccion completa (ej. 3, 4 y 6)
#   python bloque4.py ligas                           -> solo las 5 grandes ligas
#   python bloque4.py estadios entrada.xlsx [salida]  -> ejercicio 6 con cualquier Excel

import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

CARPETA = Path(__file__).resolve().parent
CACHE = CARPETA / "cache"

URL_FOOTBALL_DATA = "https://api.football-data.org/v4"
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "ProyectoMundial2026-Grupo21-ICAI"
TIMEOUT = 30          # segundos maximos de espera por peticion
INTENTOS = 3          # reintentos ante errores de red o del servidor
NO_DISPONIBLE = "No disponible"

# La temporada 2025/26 de las ligas en la API es la 2025
TEMPORADA_LIGAS = 2025
TEMPORADA_MUNDIAL = 2026

GRANDES_LIGAS = {
    "PD": "LaLiga",
    "PL": "Premier League",
    "BL1": "Bundesliga",
    "SA": "Serie A",
    "FL1": "Ligue 1",
}

POSICIONES = {
    "Goalkeeper": "Portero",
    "Defence": "Defensa",
    "Midfield": "Centrocampista",
    "Offence": "Delantero",
}

RONDAS = ["Group Stage", "Round of 32", "Round of 16", "Quarter-finals",
          "Semi-finals", "Third-place match", "Final"]

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]

# Datos de los Mundiales anteriores que da el enunciado
MUNDIALES_ANTERIORES = {"2018": (736, 385), "2022": (831, 417)}


# -----------------------------------------------------------------------------
# Peticiones HTTP con gestion de errores
# -----------------------------------------------------------------------------

def peticion_get(url, parametros, cabeceras):
    """GET con timeout y reintentos. Devuelve la respuesta o None si no se pudo obtener.

    - Error de red (sin conexion, timeout...): espera 5 s y reintenta.
    - 429 (limite de llamadas): espera lo que indica X-RequestCounter-Reset.
    - 5xx (error del servidor): espera 5 s y reintenta.
    - Otros codigos (401 token invalido, 404...): no tiene sentido reintentar.
    """
    for intento in range(1, INTENTOS + 1):
        try:
            respuesta = requests.get(url, params=parametros, headers=cabeceras, timeout=TIMEOUT)
        except requests.RequestException as error:
            print(f"  Error de red ({intento}/{INTENTOS}): {error}")
            time.sleep(5)
            continue

        if respuesta.status_code == 200:
            return respuesta
        if respuesta.status_code == 429:
            espera = int(respuesta.headers.get("X-RequestCounter-Reset", 60))
            print(f"  Limite de llamadas alcanzado, esperando {espera} s ({intento}/{INTENTOS})")
            time.sleep(espera + 1)
        elif respuesta.status_code >= 500:
            print(f"  Error {respuesta.status_code} del servidor ({intento}/{INTENTOS})")
            time.sleep(5)
        else:
            print(f"  Error {respuesta.status_code}: {respuesta.text[:200]}")
            return None
    return None


# -----------------------------------------------------------------------------
# API football-data.org (ejercicios 2, 3 y 4)
# -----------------------------------------------------------------------------

def leer_token():
    """Lee el token de la variable de entorno o, si no esta, del archivo token.env."""
    from dotenv import load_dotenv
    load_dotenv(CARPETA / "token.env")
    token = os.getenv("FOOTBALL_DATA_TOKEN")
    if not token:
        print("No se encuentra FOOTBALL_DATA_TOKEN. Copia token.env.example como token.env y pon tu token.")
        return None
    return token.strip()


def llamar_api(codigo, temporada, token):
    """Devuelve los equipos (con plantillas) de una competicion, usando la cache si existe.

    Devuelve None si la llamada no se pudo hacer; en ese caso no se guarda nada
    en la cache, para volver a intentarlo en la siguiente ejecucion.
    """
    CACHE.mkdir(exist_ok=True)
    archivo = CACHE / f"{codigo}_{temporada}.json"
    if archivo.exists():
        with open(archivo, encoding="utf-8") as f:
            return json.load(f)

    print(f"Llamando a la API: {codigo} temporada {temporada}")
    respuesta = peticion_get(f"{URL_FOOTBALL_DATA}/competitions/{codigo}/teams",
                             {"season": temporada}, {"X-Auth-Token": token})
    if respuesta is None:
        print(f"  {codigo}: {NO_DISPONIBLE}")
        return None

    datos = respuesta.json()
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    # Si no quedan llamadas en este minuto esperamos a que se reinicie el contador
    if respuesta.headers.get("X-Requests-Available-Minute") == "0":
        espera = int(respuesta.headers.get("X-RequestCounter-Reset", 60))
        print(f"  Esperando {espera} s para no pasarnos del limite")
        time.sleep(espera + 1)
    return datos


def extraer_ligas(token, ids_mundial):
    """Ejercicio 4: jugadores de las 5 grandes ligas, marcando cuales han jugado el Mundial.

    Devuelve el DataFrame de jugadores y la lista de ligas que no se pudieron descargar.
    """
    jugadores_ligas = []
    ligas_fallidas = []
    for codigo, liga in GRANDES_LIGAS.items():
        datos = llamar_api(codigo, TEMPORADA_LIGAS, token)
        if datos is None:
            ligas_fallidas.append(liga)
            continue
        for equipo in datos["teams"]:
            # En algun club la plantilla viene vacia
            for jugador in equipo.get("squad") or []:
                jugadores_ligas.append({
                    "id_jugador": jugador["id"],
                    "nombre_jugador": jugador["name"],
                    "liga": liga,
                    "equipo": equipo["name"],
                    "posicion": POSICIONES.get(jugador["position"], jugador["position"]),
                    "nacionalidad": jugador.get("nationality") or NO_DISPONIBLE,
                    "jugo_mundial": "Sí" if jugador["id"] in ids_mundial else "No",
                })
    jugadores_ligas = pd.DataFrame(jugadores_ligas, columns=["id_jugador", "nombre_jugador", "liga", "equipo",
                                                             "posicion", "nacionalidad", "jugo_mundial"])

    for liga in GRANDES_LIGAS.values():
        de_la_liga = jugadores_ligas[jugadores_ligas["liga"] == liga]
        print(f"{liga}: {len(de_la_liga)} jugadores, {(de_la_liga['jugo_mundial'] == 'Sí').sum()} en el Mundial")

    jugadores_ligas.to_excel(CARPETA / "jugadores_ligas_api.xlsx", index=False)
    print("Guardado jugadores_ligas_api.xlsx")
    return jugadores_ligas, ligas_fallidas


def extraer_jugadores(token):
    """Ejercicios 3 y 4: jugadores del Mundial con fecha de nacimiento, liga y equipo.

    Devuelve False si no se pudo obtener la plantilla del Mundial.
    """
    mundial = llamar_api("WC", TEMPORADA_MUNDIAL, token)
    if mundial is None:
        print("No se ha podido obtener la plantilla del Mundial; no se genera jugadores_api_WC26.xlsx")
        return False

    jugadores = []
    for seleccion in mundial["teams"]:
        for jugador in seleccion.get("squad") or []:
            # En las plantillas tambien aparece algun entrenador, lo quitamos
            if jugador["position"] not in POSICIONES:
                continue
            jugadores.append({
                "id_jugador": jugador["id"],
                "nombre_jugador": jugador["name"],
                "seleccion_nacional": seleccion["name"],
                "posicion": POSICIONES[jugador["position"]],
                "fecha_nacimiento": jugador.get("dateOfBirth"),
            })
    jugadores = pd.DataFrame(jugadores)
    print(f"Mundial: {len(jugadores)} jugadores de {len(mundial['teams'])} selecciones")

    # Con el id sabemos que jugadores del Mundial juegan en cada liga
    jugadores_ligas, ligas_fallidas = extraer_ligas(token, set(jugadores["id_jugador"]))
    liga_de_cada_jugador = dict(zip(jugadores_ligas["id_jugador"], jugadores_ligas["liga"]))
    equipo_de_cada_jugador = dict(zip(jugadores_ligas["id_jugador"], jugadores_ligas["equipo"]))

    # Si alguna liga no se pudo descargar no podemos afirmar que un jugador no
    # encontrado juega en "Otras ligas": su liga queda como "No disponible"
    sin_liga = NO_DISPONIBLE if ligas_fallidas else "Otras ligas"
    jugadores["liga_jugador"] = jugadores["id_jugador"].map(liga_de_cada_jugador).fillna(sin_liga)
    # El equipo solo se conoce para los jugadores de las 5 grandes ligas
    jugadores["equipo_jugador"] = jugadores["id_jugador"].map(equipo_de_cada_jugador).fillna(NO_DISPONIBLE)
    jugadores["fecha_nacimiento"] = pd.to_datetime(jugadores["fecha_nacimiento"], errors="coerce")

    print(f"Jugadores sin fecha de nacimiento ({NO_DISPONIBLE}): {jugadores['fecha_nacimiento'].isna().sum()}")
    print(f"Jugadores del Mundial en las 5 grandes ligas: {jugadores['liga_jugador'].isin(GRANDES_LIGAS.values()).sum()}")
    if ligas_fallidas:
        print(f"Ligas no disponibles: {', '.join(ligas_fallidas)}")

    jugadores.to_excel(CARPETA / "jugadores_api_WC26.xlsx", index=False)
    print("Guardado jugadores_api_WC26.xlsx")
    return True


# -----------------------------------------------------------------------------
# Ejercicio 6: coordenadas de los estadios con OpenStreetMap (Nominatim)
# -----------------------------------------------------------------------------

def crear_excel_estadios():
    """Crea estadiosWC26.xlsx (estadio, ciudad y pais) a partir de los partidos del Bloque 1."""
    partidos = pd.read_excel(CARPETA / "partidosWC26.xlsx")
    estadios = partidos[["estadio", "ciudad_partido", "pais_partido"]].drop_duplicates(subset="estadio")
    estadios.to_excel(CARPETA / "estadiosWC26.xlsx", index=False)
    print(f"Guardado estadiosWC26.xlsx con {len(estadios)} estadios")


def leer_cache_nominatim():
    archivo = CACHE / "nominatim.json"
    if archivo.exists():
        with open(archivo, encoding="utf-8") as f:
            return json.load(f)
    return {}


def guardar_cache_nominatim(cache):
    CACHE.mkdir(exist_ok=True)
    with open(CACHE / "nominatim.json", "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def buscar_coordenadas(texto, cache):
    """Devuelve (latitud, longitud) de un texto o (None, None) si no se encuentra.

    Solo se guardan en la cache las respuestas validas (incluido "no
    encontrado"); los errores de red no, para reintentarlos en otra ejecucion.
    """
    if texto in cache:
        return tuple(cache[texto]) if cache[texto] else (None, None)

    respuesta = peticion_get(URL_NOMINATIM, {"q": texto, "format": "json", "limit": 1},
                             {"User-Agent": USER_AGENT})
    time.sleep(1)  # Politica de Nominatim: como mucho una peticion por segundo
    if respuesta is None:
        return None, None

    resultados = respuesta.json()
    coordenadas = [float(resultados[0]["lat"]), float(resultados[0]["lon"])] if resultados else None
    cache[texto] = coordenadas
    guardar_cache_nominatim(cache)
    return tuple(coordenadas) if coordenadas else (None, None)


def coordenadas_estadios(excel_entrada, excel_salida=None):
    """Ejercicio 6: anade latitud y longitud a un Excel con nombres de estadios.

    Usa la columna "estadio" (o la primera columna si no existe). Los estadios
    que no se encuentran quedan con estado_coordenadas = "No disponible".
    """
    excel_salida = excel_salida or CARPETA / "estadiosWC26_coordenadas.xlsx"
    estadios = pd.read_excel(excel_entrada)
    columna = "estadio" if "estadio" in estadios.columns else estadios.columns[0]
    cache = leer_cache_nominatim()

    latitudes, longitudes = [], []
    for i in range(len(estadios)):
        nombre = str(estadios[columna].iloc[i])

        # En nuestros datos el nombre real del estadio va entre parentesis al
        # final ("Mexico City Stadium (Estadio Azteca)"), que es como aparece
        # en OpenStreetMap: probamos primero ese nombre con la ciudad, despues
        # el nombre solo y por ultimo el texto completo
        busquedas = []
        if "(" in nombre and ")" in nombre:
            nombre_real = nombre.split("(")[1].split(")")[0]
            if "ciudad_partido" in estadios.columns:
                busquedas.append(f"{nombre_real}, {estadios['ciudad_partido'].iloc[i]}")
            busquedas.append(nombre_real)
        busquedas.append(nombre)

        lat, lon = None, None
        for busqueda in busquedas:
            lat, lon = buscar_coordenadas(busqueda, cache)
            if lat is not None:
                break

        print(f"{nombre}: {lat}, {lon}" if lat is not None else f"{nombre}: {NO_DISPONIBLE}")
        latitudes.append(lat)
        longitudes.append(lon)

    estadios["latitud"] = latitudes
    estadios["longitud"] = longitudes
    estadios["estado_coordenadas"] = ["OK" if lat is not None else NO_DISPONIBLE for lat in latitudes]
    estadios.to_excel(excel_salida, index=False)
    print(f"Guardado {Path(excel_salida).name}")


# -----------------------------------------------------------------------------
# Ejecucion desde la terminal
# -----------------------------------------------------------------------------

def terminal(argumentos):
    orden = argumentos[0]
    if orden == "extraer":
        token = leer_token()
        if token is None:
            return
        if extraer_jugadores(token):
            crear_excel_estadios()
            coordenadas_estadios(CARPETA / "estadiosWC26.xlsx")
            print("Listo. Para ver los graficos: streamlit run bloque4.py")
    elif orden == "ligas":
        # Solo las 5 grandes ligas, con los jugadores del Mundial ya extraidos
        token = leer_token()
        if token is not None:
            ids_mundial = set(pd.read_excel(CARPETA / "jugadores_api_WC26.xlsx")["id_jugador"])
            extraer_ligas(token, ids_mundial)
    elif orden == "estadios" and len(argumentos) > 1:
        coordenadas_estadios(argumentos[1], argumentos[2] if len(argumentos) > 2 else None)
    else:
        print("Uso: python bloque4.py extraer | ligas | estadios entrada.xlsx [salida.xlsx]")


# -----------------------------------------------------------------------------
# Graficos con Streamlit (ejercicios 3, 4 y 7)
# -----------------------------------------------------------------------------

def pestana_fechas(jugadores):
    """Ejercicio 3: distribucion de la fecha de nacimiento (efecto de la edad relativa)."""
    st.header("3. Fecha de nacimiento de los jugadores")

    con_fecha = jugadores.dropna(subset=["fecha_nacimiento"]).copy()
    st.write(f"Jugadores con fecha de nacimiento: {len(con_fecha)} de {len(jugadores)} "
             f"({len(jugadores) - len(con_fecha)} {NO_DISPONIBLE.lower()})")

    con_fecha["mes"] = con_fecha["fecha_nacimiento"].dt.month
    con_fecha["trimestre"] = con_fecha["fecha_nacimiento"].dt.quarter

    agrupar = st.radio("Agrupar por", ["Mes", "Trimestre"], horizontal=True)
    if agrupar == "Mes":
        conteo = con_fecha["mes"].value_counts().reindex(range(1, 13), fill_value=0).reset_index()
        conteo.columns = ["periodo", "jugadores"]
        conteo["periodo"] = MESES
        esperado = 100 / 12
    else:
        conteo = con_fecha["trimestre"].value_counts().reindex(range(1, 5), fill_value=0).reset_index()
        conteo.columns = ["periodo", "jugadores"]
        conteo["periodo"] = ["Enero - Marzo", "Abril - Junio", "Julio - Septiembre", "Octubre - Diciembre"]
        esperado = 25
    conteo["porcentaje"] = conteo["jugadores"] / conteo["jugadores"].sum() * 100

    # Barras con el porcentaje y una linea con lo esperado si los nacimientos
    # estuvieran repartidos por igual: asi se ve a simple vista el sesgo
    fig = px.bar(conteo, x="periodo", y="porcentaje", text="jugadores",
                 labels={"periodo": "Fecha de nacimiento", "porcentaje": "% de jugadores"},
                 title="Jugadores del Mundial 2026 según cuándo nacieron")
    fig.add_hline(y=esperado, line_dash="dash", annotation_text="Si estuvieran repartidos por igual")
    st.plotly_chart(fig)

    trimestres = (con_fecha["trimestre"].value_counts(normalize=True) * 100).reindex(range(1, 5), fill_value=0)
    nombres_trimestres = ["enero y marzo", "abril y junio", "julio y septiembre", "octubre y diciembre"]
    for i in range(4):
        st.write(f"Nacidos entre {nombres_trimestres[i]}: {trimestres[i + 1]:.1f} %")

    por_posicion = con_fecha.groupby(["posicion", "trimestre"]).size().reset_index(name="jugadores")
    por_posicion["trimestre"] = "T" + por_posicion["trimestre"].astype(str)
    total_posicion = por_posicion.groupby("posicion")["jugadores"].transform("sum")
    por_posicion["porcentaje"] = por_posicion["jugadores"] / total_posicion * 100

    fig = px.bar(por_posicion, x="posicion", y="porcentaje", color="trimestre", barmode="group",
                 labels={"posicion": "Posición", "porcentaje": "% de jugadores"},
                 title="Trimestre de nacimiento según la posición")
    st.plotly_chart(fig)

    # Las cifras de las conclusiones se calculan con los datos
    meses = (con_fecha["mes"].value_counts(normalize=True) * 100).reindex(range(1, 13), fill_value=0)
    porteros = con_fecha[con_fecha["posicion"] == "Portero"]["trimestre"].value_counts(normalize=True) * 100
    decreciente = trimestres.is_monotonic_decreasing
    segunda_mitad = trimestres[3] + trimestres[4]

    st.subheader("Conclusiones")
    st.write(f"""
Hay más jugadores nacidos a principio de año. Entre enero y marzo nacieron el
{trimestres[1]:.1f} % de los jugadores del Mundial y entre octubre y diciembre solo el
{trimestres[4]:.1f} %, cuando si no hubiera ningún efecto cada trimestre tendría más o menos un 25 %.
{"Además el porcentaje baja trimestre a trimestre, así que no es algo puntual de un mes concreto."
 if decreciente else ""}

Por meses, febrero tiene un {meses[2]:.1f} % a pesar de ser el mes más corto, mientras que
noviembre y diciembre se quedan en un {meses[11]:.1f} % y un {meses[12]:.1f} %.

Esto coincide con lo que dicen los estudios que menciona el enunciado (efecto de la edad
relativa). Nuestra explicación es que en el fútbol base los equipos se forman por año de
nacimiento, y un niño nacido en enero puede tener casi un año más de desarrollo físico que
uno nacido en diciembre. Por eso es más fácil que los nacidos al principio del año destaquen,
entren en las academias y lleguen a profesionales.

Por posición, donde más se nota es en los porteros: el {porteros.get(1, 0):.1f} % nació en el
primer trimestre y solo el {porteros.get(4, 0):.1f} % en el último. Tiene sentido porque en la
portería la altura y el físico pesan mucho cuando se es joven.

Aun así, el efecto no es determinante: el {segunda_mitad:.1f} % de los jugadores nació en la
segunda mitad del año.
""")


def pestana_ligas(jugadores):
    """Ejercicio 4: jugadores de las 5 grandes ligas y comparacion con 2018 y 2022."""
    st.header("4. Jugadores de las 5 grandes ligas")

    en_grandes_ligas = jugadores[jugadores["liga_jugador"].isin(GRANDES_LIGAS.values())]
    porcentaje_total = len(en_grandes_ligas) / len(jugadores) * 100
    st.write(f"Jugadores del Mundial que juegan en las 5 grandes ligas: {len(en_grandes_ligas)} "
             f"de {len(jugadores)}, un {porcentaje_total:.1f} %")
    if (jugadores["liga_jugador"] == NO_DISPONIBLE).any():
        st.warning("Alguna liga no se pudo descargar: hay jugadores con la liga 'No disponible'.")

    # Todos los jugadores de cada liga y cuantos de ellos han jugado el Mundial
    st.subheader("Jugadores de cada liga que han jugado el Mundial")
    archivo_ligas = CARPETA / "jugadores_ligas_api.xlsx"
    if not archivo_ligas.exists():
        st.info("Falta jugadores_ligas_api.xlsx, hay que ejecutar: python bloque4.py ligas")
    else:
        jugadores_ligas = pd.read_excel(archivo_ligas)
        resumen_ligas = jugadores_ligas.groupby("liga").agg(
            jugadores_liga=("id_jugador", "count"),
            jugaron_mundial=("jugo_mundial", lambda s: (s == "Sí").sum())
        ).reset_index()
        resumen_ligas["porcentaje"] = (resumen_ligas["jugaron_mundial"] / resumen_ligas["jugadores_liga"] * 100).round(1)
        resumen_ligas = resumen_ligas.sort_values("porcentaje", ascending=False)

        st.write(f"En total hemos extraído {len(jugadores_ligas)} jugadores de las 5 grandes ligas, "
                 f"de los que {(jugadores_ligas['jugo_mundial'] == 'Sí').sum()} han jugado el Mundial.")

        fig = px.bar(resumen_ligas, x="liga", y=["jugadores_liga", "jugaron_mundial"], barmode="group",
                     labels={"liga": "Liga", "value": "Jugadores", "variable": ""},
                     title="Jugadores de cada liga y cuántos han jugado el Mundial 2026")
        fig.for_each_trace(lambda t: t.update(name={"jugadores_liga": "Jugadores en la liga",
                                                     "jugaron_mundial": "Han jugado el Mundial"}[t.name]))
        st.plotly_chart(fig)
        st.dataframe(resumen_ligas.rename(columns={"liga": "Liga", "jugadores_liga": "Jugadores en la liga",
                                                   "jugaron_mundial": "Han jugado el Mundial",
                                                   "porcentaje": "% que ha jugado el Mundial"}),
                     hide_index=True)

        with st.expander("Ver todos los jugadores de las 5 grandes ligas"):
            liga_elegida = st.selectbox("Liga", list(GRANDES_LIGAS.values()))
            st.dataframe(jugadores_ligas[jugadores_ligas["liga"] == liga_elegida]
                         .drop(columns="id_jugador").sort_values(["equipo", "nombre_jugador"]),
                         hide_index=True)

    por_liga = en_grandes_ligas["liga_jugador"].value_counts().reset_index()
    por_liga.columns = ["liga", "jugadores"]
    fig = px.bar(por_liga, x="liga", y="jugadores", text="jugadores",
                 labels={"liga": "Liga", "jugadores": "Jugadores"},
                 title="Ligas más representadas en el Mundial 2026")
    st.plotly_chart(fig)

    por_seleccion = jugadores.groupby(["seleccion_nacional", "liga_jugador"]).size().reset_index(name="jugadores")
    total_seleccion = por_seleccion.groupby("seleccion_nacional")["jugadores"].transform("sum")
    por_seleccion["porcentaje"] = por_seleccion["jugadores"] / total_seleccion * 100

    # Porcentaje de cada seleccion en las grandes ligas, para ordenar el grafico
    porcentaje_grandes = (por_seleccion[por_seleccion["liga_jugador"].isin(GRANDES_LIGAS.values())]
                          .groupby("seleccion_nacional")["porcentaje"].sum()
                          .reindex(jugadores["seleccion_nacional"].unique(), fill_value=0)
                          .sort_values())

    fig = px.bar(por_seleccion, x="porcentaje", y="seleccion_nacional", color="liga_jugador",
                 orientation="h", hover_data=["jugadores"],
                 category_orders={"seleccion_nacional": porcentaje_grandes.index.tolist(),
                                  "liga_jugador": list(GRANDES_LIGAS.values()) + ["Otras ligas", NO_DISPONIBLE]},
                 labels={"porcentaje": "% de jugadores", "seleccion_nacional": "Selección",
                         "liga_jugador": "Liga"},
                 title="Ligas en las que juegan los jugadores de cada selección")
    fig.update_layout(height=1100)
    st.plotly_chart(fig)

    # Comparamos con los datos de 2018 y 2022 que da el enunciado
    comparacion = pd.DataFrame({
        "Mundial": list(MUNDIALES_ANTERIORES) + ["2026"],
        "Jugadores totales": [total for total, _ in MUNDIALES_ANTERIORES.values()] + [len(jugadores)],
        "Jugadores 5 grandes ligas": [grandes for _, grandes in MUNDIALES_ANTERIORES.values()] + [len(en_grandes_ligas)],
    })
    comparacion["Porcentaje"] = (comparacion["Jugadores 5 grandes ligas"] / comparacion["Jugadores totales"] * 100).round(1)

    fig = px.bar(comparacion, x="Mundial", y="Porcentaje", text="Porcentaje",
                 hover_data=["Jugadores totales", "Jugadores 5 grandes ligas"],
                 labels={"Porcentaje": "% de jugadores en las 5 grandes ligas"},
                 title="Jugadores de las 5 grandes ligas en los últimos Mundiales")
    st.plotly_chart(fig)
    st.dataframe(comparacion, hide_index=True)

    # Las cifras de las conclusiones se calculan con los datos
    ligas = por_liga.set_index("liga")["jugadores"]
    mas_grandes = porcentaje_grandes.sort_values(ascending=False).head(3)
    sin_grandes = porcentaje_grandes[porcentaje_grandes == 0].index.tolist()
    por_2018, por_2022, por_2026 = comparacion["Porcentaje"]

    st.subheader("Conclusiones")
    st.write(f"""
De los {len(jugadores)} jugadores del Mundial, {len(en_grandes_ligas)} juegan en alguna de las 5 grandes
ligas, un {porcentaje_total:.1f} %. La liga más representada es la {ligas.index[0]} con {ligas.iloc[0]}
jugadores, seguida de la {ligas.index[1]} con {ligas.iloc[1]}. Después van
{", ".join(f"{liga} ({n})" for liga, n in ligas.iloc[2:].items())}. Esto encaja con que la
Premier es la liga con más dinero y la que más jugadores extranjeros ficha.

Por selecciones hay muchísima diferencia. Las que más jugadores tienen en las grandes ligas son
{", ".join(f"{seleccion} ({porcentaje:.0f} %)" for seleccion, porcentaje in mas_grandes.items())}. En cambio {", ".join(sin_grandes) if sin_grandes else "ninguna selección"}
no tienen ningún jugador en ellas: sus jugadores juegan casi todos en sus ligas locales o en
ligas de su región.

Comparando con los Mundiales anteriores sí que se nota el cambio de formato. En 2018 y 2022
había 32 selecciones y alrededor de la mitad de los jugadores jugaba en las 5 grandes ligas,
un {por_2018} % y un {por_2022} %. En 2026, con 48 selecciones, el porcentaje baja al {por_2026} %.
El número de jugadores de las grandes ligas ha pasado de {MUNDIALES_ANTERIORES["2022"][1]} a
{len(en_grandes_ligas)}, mucho menos de lo que ha crecido el total de jugadores
({MUNDIALES_ANTERIORES["2022"][0]} a {len(jugadores)}). Es decir, la mayoría de los jugadores nuevos
vienen de las selecciones que se han clasificado gracias a la ampliación, que tienen muy pocos
jugadores en las grandes ligas.

Hay que tener en cuenta que para las ligas hemos usado las plantillas de la temporada 2025/26,
que es la que terminó justo antes del Mundial.
""")


def pestana_mapa(partidos, estadios):
    """Ejercicio 7: mapa de Norteamerica con una burbuja por estadio, filtrable por ronda."""
    st.header("7. Estadios del Mundial 2026")

    ronda = st.selectbox("Ronda", ["Todas"] + RONDAS)
    partidos_ronda = partidos.copy() if ronda == "Todas" else partidos[partidos["ronda"] == ronda].copy()

    partidos_ronda["goles"] = partidos_ronda["marcador_local"] + partidos_ronda["marcador_visitante"]
    resumen = partidos_ronda.groupby("estadio").agg(
        partidos_jugados=("index_partido", "count"),
        goles_marcados=("goles", "sum")
    ).reset_index()
    mapa = resumen.merge(estadios[["estadio", "ciudad_partido", "latitud", "longitud"]], on="estadio")

    # Los estadios sin coordenadas no se pueden dibujar: se avisa de cuales son
    sin_coordenadas = mapa[mapa["latitud"].isna() | mapa["longitud"].isna()]
    if len(sin_coordenadas) > 0:
        st.warning(f"Coordenadas no disponibles para: {', '.join(sin_coordenadas['estadio'])}")
    mapa = mapa.dropna(subset=["latitud", "longitud"])

    if len(mapa) == 0:
        st.warning("No hay partidos en esta ronda")
        return

    # Tamaño = partidos jugados y color = goles marcados, como pide el enunciado
    fig = px.scatter_geo(mapa, lat="latitud", lon="longitud",
                         size="partidos_jugados", color="goles_marcados",
                         hover_name="estadio", hover_data=["ciudad_partido", "partidos_jugados", "goles_marcados"],
                         scope="north america", size_max=40,
                         labels={"partidos_jugados": "Partidos", "goles_marcados": "Goles",
                                 "ciudad_partido": "Ciudad"},
                         title="Partidos y goles en cada estadio - " + ronda)
    fig.update_geos(showcountries=True, showsubunits=True)
    fig.update_layout(height=650)
    st.plotly_chart(fig)
    st.dataframe(mapa.sort_values("partidos_jugados", ascending=False), hide_index=True)


def dashboard():
    st.title("Análisis del Mundial 2026 - Bloque 4")

    necesarios = ["jugadores_api_WC26.xlsx", "estadiosWC26_coordenadas.xlsx", "partidosWC26.xlsx"]
    faltan = [archivo for archivo in necesarios if not (CARPETA / archivo).exists()]
    if faltan:
        st.error(f"Faltan {', '.join(faltan)}. Primero hay que ejecutar: python bloque4.py extraer")
        st.stop()

    jugadores = pd.read_excel(CARPETA / "jugadores_api_WC26.xlsx")
    jugadores["fecha_nacimiento"] = pd.to_datetime(jugadores["fecha_nacimiento"], errors="coerce")
    partidos = pd.read_excel(CARPETA / "partidosWC26.xlsx")
    estadios = pd.read_excel(CARPETA / "estadiosWC26_coordenadas.xlsx")

    pestana1, pestana2, pestana3 = st.tabs(["Fechas de nacimiento", "5 grandes ligas", "Mapa de estadios"])
    with pestana1:
        pestana_fechas(jugadores)
    with pestana2:
        pestana_ligas(jugadores)
    with pestana3:
        pestana_mapa(partidos, estadios)


# Con "streamlit run bloque4.py" se muestra el dashboard; con
# "python bloque4.py <orden>" se ejecuta la extraccion desde la terminal
if get_script_run_ctx(suppress_warning=True) is not None:
    dashboard()
elif len(sys.argv) > 1:
    terminal(sys.argv[1:])
else:
    print("Para ver los graficos: streamlit run bloque4.py")
    print("Para extraer los datos: python bloque4.py extraer | ligas | estadios entrada.xlsx [salida.xlsx]")
