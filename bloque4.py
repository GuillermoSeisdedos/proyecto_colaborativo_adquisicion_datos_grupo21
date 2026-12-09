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

import json
import os
import sys
import time

import pandas as pd
import plotly.express as px
import requests

URL_FOOTBALL_DATA = "https://api.football-data.org/v4"
URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "ProyectoMundial2026-Grupo21-ICAI"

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


# -----------------------------------------------------------------------------
# API football-data.org
# -----------------------------------------------------------------------------

def leer_token():
    from dotenv import load_dotenv
    load_dotenv("token.env")
    token = os.getenv("FOOTBALL_DATA_TOKEN")
    if token is None:
        print("No se encuentra FOOTBALL_DATA_TOKEN en token.env")
        sys.exit()
    return token.strip()


def llamar_api(codigo, temporada, token):
    # Si ya hemos hecho esta llamada antes, la leemos de la carpeta cache
    if not os.path.exists("cache"):
        os.mkdir("cache")
    archivo = "cache/" + codigo + "_" + str(temporada) + ".json"
    if os.path.exists(archivo):
        with open(archivo, encoding="utf-8") as f:
            return json.load(f)

    url = URL_FOOTBALL_DATA + "/competitions/" + codigo + "/teams"
    cabeceras = {"X-Auth-Token": token}
    respuesta = requests.get(url, headers=cabeceras, params={"season": temporada})

    # Si nos pasamos del limite esperamos lo que diga la API y repetimos
    if respuesta.status_code == 429:
        espera = int(respuesta.headers.get("X-RequestCounter-Reset", 60))
        print("Limite de llamadas alcanzado, esperando", espera, "segundos")
        time.sleep(espera + 1)
        respuesta = requests.get(url, headers=cabeceras, params={"season": temporada})

    if respuesta.status_code != 200:
        print("Error", respuesta.status_code, "en", codigo, ":", respuesta.text)
        sys.exit()

    datos = respuesta.json()
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    # Si no quedan llamadas en este minuto esperamos a que se reinicie
    if respuesta.headers.get("X-Requests-Available-Minute") == "0":
        espera = int(respuesta.headers.get("X-RequestCounter-Reset", 60))
        print("Esperando", espera, "segundos para no pasarnos del limite")
        time.sleep(espera + 1)

    return datos


def extraer_ligas(token, ids_mundial):
    # Ejercicio 4: extraemos todos los jugadores de las 5 grandes ligas y
    # marcamos cuales han jugado el Mundial. 
    jugadores_ligas = []
    for codigo in GRANDES_LIGAS:
        datos = llamar_api(codigo, TEMPORADA_LIGAS, token)
        for equipo in datos["teams"]:
            if equipo.get("squad") is None:
                continue
            for jugador in equipo["squad"]:
                jugadores_ligas.append({
                    "id_jugador": jugador["id"],
                    "nombre_jugador": jugador["name"],
                    "liga": GRANDES_LIGAS[codigo],
                    "equipo": equipo["name"],
                    "posicion": POSICIONES.get(jugador["position"], jugador["position"]),
                    "nacionalidad": jugador.get("nationality"),
                    "jugo_mundial": "Sí" if jugador["id"] in ids_mundial else "No",
                })
    jugadores_ligas = pd.DataFrame(jugadores_ligas)

    for liga in GRANDES_LIGAS.values():
        de_la_liga = jugadores_ligas[jugadores_ligas["liga"] == liga]
        print(liga, ":", len(de_la_liga), "jugadores,", (de_la_liga["jugo_mundial"] == "Sí").sum(), "en el Mundial")

    jugadores_ligas.to_excel("jugadores_ligas_api.xlsx", index=False)
    print("Guardado jugadores_ligas_api.xlsx")
    return jugadores_ligas


def extraer_jugadores(token):
    # Ejercicio 3: con las plantillas del Mundial tenemos todos los jugadores
    # que lo han disputado y su fecha de nacimiento
    mundial = llamar_api("WC", TEMPORADA_MUNDIAL, token)
    jugadores = []
    for seleccion in mundial["teams"]:
        for jugador in seleccion["squad"]:
            # En las plantillas tambien aparece algun entrenador, lo quitamos
            if jugador["position"] not in POSICIONES:
                continue
            jugadores.append({
                "id_jugador": jugador["id"],
                "nombre_jugador": jugador["name"],
                "seleccion_nacional": seleccion["name"],
                "posicion": POSICIONES[jugador["position"]],
                "fecha_nacimiento": jugador["dateOfBirth"],
            })
    jugadores = pd.DataFrame(jugadores)
    print("Mundial:", len(jugadores), "jugadores de", len(mundial["teams"]), "selecciones")

    # Ejercicio 4: jugadores de las 5 grandes ligas. Con el id sabemos que jugadores del Mundial juegan en cada liga
    jugadores_ligas = extraer_ligas(token, set(jugadores["id_jugador"]))
    liga_de_cada_jugador = dict(zip(jugadores_ligas["id_jugador"], jugadores_ligas["liga"]))
    equipo_de_cada_jugador = dict(zip(jugadores_ligas["id_jugador"], jugadores_ligas["equipo"]))

    ligas = []
    equipos = []
    for id_jugador in jugadores["id_jugador"]:
        if id_jugador in liga_de_cada_jugador:
            ligas.append(liga_de_cada_jugador[id_jugador])
            equipos.append(equipo_de_cada_jugador[id_jugador])
        else:
            ligas.append("Otras ligas")
            equipos.append(None)

    jugadores["liga_jugador"] = ligas
    jugadores["equipo_jugador"] = equipos
    jugadores["fecha_nacimiento"] = pd.to_datetime(jugadores["fecha_nacimiento"])

    print("Jugadores sin fecha de nacimiento:", jugadores["fecha_nacimiento"].isna().sum())
    print("Jugadores del Mundial en las 5 grandes ligas:", (jugadores["liga_jugador"] != "Otras ligas").sum())

    jugadores.to_excel("jugadores_api_WC26.xlsx", index=False)
    print("Guardado jugadores_api_WC26.xlsx")


# -----------------------------------------------------------------------------
# Ejercicio 6: coordenadas de los estadios con OpenStreetMap
# -----------------------------------------------------------------------------

def crear_excel_estadios():
    partidos = pd.read_excel("partidosWC26.xlsx")
    estadios = partidos[["estadio", "ciudad_partido", "pais_partido"]].drop_duplicates(subset="estadio")
    estadios.to_excel("estadiosWC26.xlsx", index=False)
    print("Guardado estadiosWC26.xlsx con", len(estadios), "estadios")


def buscar_coordenadas(texto):
    parametros = {"q": texto, "format": "json", "limit": 1}
    respuesta = requests.get(URL_NOMINATIM, params=parametros, headers={"User-Agent": USER_AGENT})
    time.sleep(1)  # Nominatim pide como mucho una peticion por segundo
    if respuesta.status_code != 200:
        return None, None
    resultados = respuesta.json()
    if len(resultados) == 0:
        return None, None
    return float(resultados[0]["lat"]), float(resultados[0]["lon"])


def coordenadas_estadios(excel_entrada, excel_salida="estadiosWC26_coordenadas.xlsx"):
    estadios = pd.read_excel(excel_entrada)

    # Si el Excel no tiene la columna estadio usamos la primera columna
    if "estadio" in estadios.columns:
        columna = "estadio"
    else:
        columna = estadios.columns[0]

    latitudes = []
    longitudes = []
    for i in range(len(estadios)):
        nombre = str(estadios[columna].iloc[i])

        # En nuestros datos el nombre real del estadio va entre parentesis al
        # final, que es como aparece en OpenStreetMap, asi que probamos primero ese
        busquedas = []
        if "(" in nombre and ")" in nombre:
            nombre_real = nombre.split("(")[1].split(")")[0]
            if "ciudad_partido" in estadios.columns:
                busquedas.append(nombre_real + ", " + str(estadios["ciudad_partido"].iloc[i]))
            busquedas.append(nombre_real)
        busquedas.append(nombre)

        lat, lon = None, None
        for busqueda in busquedas:
            lat, lon = buscar_coordenadas(busqueda)
            if lat is not None:
                break

        print(nombre, ":", lat, lon)
        latitudes.append(lat)
        longitudes.append(lon)

    estadios["latitud"] = latitudes
    estadios["longitud"] = longitudes
    estadios.to_excel(excel_salida, index=False)
    print("Guardado", excel_salida)


# -----------------------------------------------------------------------------
# Ejecucion desde la terminal
# -----------------------------------------------------------------------------

if len(sys.argv) > 1 and sys.argv[1] == "extraer":
    token = leer_token()
    extraer_jugadores(token)
    crear_excel_estadios()
    coordenadas_estadios("estadiosWC26.xlsx")
    print("Listo, para ver los graficos: streamlit run bloque4.py")
    sys.exit()

# Solo los jugadores de las 5 grandes ligas (5 llamadas), usando los jugadores del Mundial que ya tenemos en jugadores_api_WC26.xlsx
if len(sys.argv) > 1 and sys.argv[1] == "ligas":
    token = leer_token()
    ids_mundial = set(pd.read_excel("jugadores_api_WC26.xlsx")["id_jugador"])
    extraer_ligas(token, ids_mundial)
    sys.exit()

if len(sys.argv) > 2 and sys.argv[1] == "estadios":
    if len(sys.argv) > 3:
        coordenadas_estadios(sys.argv[2], sys.argv[3])
    else:
        coordenadas_estadios(sys.argv[2])
    sys.exit()


# -----------------------------------------------------------------------------
# Graficos con Streamlit
# -----------------------------------------------------------------------------

import streamlit as st

st.title("Análisis del Mundial 2026 - Bloque 4")

if not os.path.exists("jugadores_api_WC26.xlsx") or not os.path.exists("estadiosWC26_coordenadas.xlsx"):
    st.error("Faltan los Excel del bloque 4, primero hay que ejecutar: python bloque4.py extraer")
    st.stop()

jugadores = pd.read_excel("jugadores_api_WC26.xlsx")
jugadores["fecha_nacimiento"] = pd.to_datetime(jugadores["fecha_nacimiento"])
partidos = pd.read_excel("partidosWC26.xlsx")
partidos["ronda"] = partidos["ronda"].str.strip()
estadios = pd.read_excel("estadiosWC26_coordenadas.xlsx")

pestana1, pestana2, pestana3 = st.tabs([
    "Fechas de nacimiento",
    "5 grandes ligas",
    "Mapa de estadios"
])

# 3. Fechas de nacimiento
with pestana1:
    st.header("3. Fecha de nacimiento de los jugadores")

    con_fecha = jugadores.dropna(subset=["fecha_nacimiento"]).copy()
    st.write(f"Jugadores con fecha de nacimiento: {len(con_fecha)} de {len(jugadores)}")

    con_fecha["mes"] = con_fecha["fecha_nacimiento"].dt.month
    con_fecha["trimestre"] = con_fecha["fecha_nacimiento"].dt.quarter

    agrupar = st.radio("Agrupar por", ["Mes", "Trimestre"], horizontal=True)

    if agrupar == "Mes":
        conteo = con_fecha["mes"].value_counts().reindex(range(1, 13), fill_value=0).reset_index()
        conteo.columns = ["mes", "jugadores"]
        conteo["mes"] = MESES
        esperado = 100 / 12
    else:
        conteo = con_fecha["trimestre"].value_counts().reindex(range(1, 5), fill_value=0).reset_index()
        conteo.columns = ["mes", "jugadores"]
        conteo["mes"] = ["Enero - Marzo", "Abril - Junio", "Julio - Septiembre", "Octubre - Diciembre"]
        esperado = 25

    conteo["porcentaje"] = conteo["jugadores"] / conteo["jugadores"].sum() * 100

    fig = px.bar(conteo, x="mes", y="porcentaje", text="jugadores",
                 labels={"mes": "Fecha de nacimiento", "porcentaje": "% de jugadores"},
                 title="Jugadores del Mundial 2026 según cuándo nacieron")
    fig.add_hline(y=esperado, line_dash="dash", annotation_text="Si estuvieran repartidos por igual")
    st.plotly_chart(fig)

    trimestres = con_fecha["trimestre"].value_counts(normalize=True) * 100
    nombres_trimestres = ["enero y marzo", "abril y junio", "julio y septiembre", "octubre y diciembre"]
    for i in range(4):
        porcentaje = round(trimestres.get(i + 1, 0), 1)
        st.write(f"Nacidos entre {nombres_trimestres[i]}: {porcentaje} %")

    por_posicion = con_fecha.groupby(["posicion", "trimestre"]).size().reset_index(name="jugadores")
    por_posicion["trimestre"] = "T" + por_posicion["trimestre"].astype(str)
    total_posicion = por_posicion.groupby("posicion")["jugadores"].transform("sum")
    por_posicion["porcentaje"] = por_posicion["jugadores"] / total_posicion * 100

    fig = px.bar(por_posicion, x="posicion", y="porcentaje", color="trimestre", barmode="group",
                 labels={"posicion": "Posición", "porcentaje": "% de jugadores"},
                 title="Trimestre de nacimiento según la posición")
    st.plotly_chart(fig)

    st.subheader("Conclusiones")
    st.write("""
Se ve claramente que hay más jugadores nacidos a principio de año. Entre enero y marzo
nacieron el 28.8 % de los jugadores del Mundial y entre octubre y diciembre solo el 20.4 %,
cuando si no hubiera ningún efecto cada trimestre tendría más o menos un 25 %. Además el
porcentaje va bajando trimestre a trimestre, así que no es algo puntual de un mes concreto.

Por meses pasa lo mismo: febrero tiene casi un 10 % a pesar de ser el mes más corto,
mientras que noviembre y diciembre se quedan en un 6-7 %.

Esto coincide con lo que dicen los estudios que menciona el enunciado. Nuestra explicación
es que en el fútbol base los equipos se forman por año de nacimiento, y un niño nacido en
enero puede tener casi un año más de desarrollo físico que uno nacido en diciembre. Por eso
es más fácil que los nacidos al principio del año destaquen, entren en las academias y
lleguen a profesionales.

Si lo separamos por posición, donde más se nota es en los porteros: el 33.1 % nació en el
primer trimestre y solo el 13.1 % en el último. Tiene sentido porque en la portería la
altura y el físico pesan mucho cuando se es joven.

Aun así, el efecto no es determinante, ya que casi la mitad de los jugadores nació en la
segunda mitad del año.
""")

# 4. Jugadores de las 5 grandes ligas
with pestana2:
    st.header("4. Jugadores de las 5 grandes ligas")

    en_grandes_ligas = jugadores[jugadores["liga_jugador"] != "Otras ligas"]
    porcentaje_total = round(len(en_grandes_ligas) / len(jugadores) * 100, 1)
    st.write(f"Jugadores del Mundial que juegan en las 5 grandes ligas: {len(en_grandes_ligas)} de {len(jugadores)}, un {porcentaje_total} %")

    # Todos los jugadores de cada liga y cuantos de ellos han jugado el Mundial
    st.subheader("Jugadores de cada liga que han jugado el Mundial")
    if not os.path.exists("jugadores_ligas_api.xlsx"):
        st.info("Falta jugadores_ligas_api.xlsx, hay que ejecutar: python bloque4.py ligas")
    else:
        jugadores_ligas = pd.read_excel("jugadores_ligas_api.xlsx")
        resumen_ligas = jugadores_ligas.groupby("liga").agg(
            jugadores_liga=("id_jugador", "count"),
            jugaron_mundial=("jugo_mundial", lambda s: (s == "Sí").sum())
        ).reset_index()
        resumen_ligas["porcentaje"] = round(resumen_ligas["jugaron_mundial"] / resumen_ligas["jugadores_liga"] * 100, 1)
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

    # Ordenamos las selecciones de menos a mas jugadores en las grandes ligas
    porcentaje_grandes = por_seleccion[por_seleccion["liga_jugador"] != "Otras ligas"]
    porcentaje_grandes = porcentaje_grandes.groupby("seleccion_nacional")["porcentaje"].sum()
    orden = []
    for seleccion in jugadores["seleccion_nacional"].unique():
        orden.append([porcentaje_grandes.get(seleccion, 0), seleccion])
    orden.sort()
    orden_selecciones = [seleccion for porcentaje, seleccion in orden]

    fig = px.bar(por_seleccion, x="porcentaje", y="seleccion_nacional", color="liga_jugador",
                 orientation="h", hover_data=["jugadores"],
                 category_orders={"seleccion_nacional": orden_selecciones,
                                  "liga_jugador": list(GRANDES_LIGAS.values()) + ["Otras ligas"]},
                 labels={"porcentaje": "% de jugadores", "seleccion_nacional": "Selección",
                         "liga_jugador": "Liga"},
                 title="Ligas en las que juegan los jugadores de cada selección")
    fig.update_layout(height=1100)
    st.plotly_chart(fig)

    # Comparamos con los datos de 2018 y 2022 que da el enunciado
    comparacion = pd.DataFrame({
        "Mundial": ["2018", "2022", "2026"],
        "Jugadores totales": [736, 831, len(jugadores)],
        "Jugadores 5 grandes ligas": [385, 417, len(en_grandes_ligas)],
    })
    comparacion["Porcentaje"] = round(comparacion["Jugadores 5 grandes ligas"] / comparacion["Jugadores totales"] * 100, 1)

    fig = px.bar(comparacion, x="Mundial", y="Porcentaje", text="Porcentaje",
                 hover_data=["Jugadores totales", "Jugadores 5 grandes ligas"],
                 labels={"Porcentaje": "% de jugadores en las 5 grandes ligas"},
                 title="Jugadores de las 5 grandes ligas en los últimos Mundiales")
    st.plotly_chart(fig)
    st.dataframe(comparacion, hide_index=True)

    st.subheader("Conclusiones")
    st.write("""
De los 1248 jugadores del Mundial, 485 juegan en alguna de las 5 grandes ligas, un 38.9 %.
La liga más representada con diferencia es la Premier League con 159 jugadores, seguida
de la Bundesliga con 102. LaLiga, la Ligue 1 y la Serie A están bastante igualadas, con
80, 78 y 66 jugadores. Esto encaja con que la Premier es la liga con más dinero y la que
más jugadores extranjeros ficha.

Por selecciones hay muchísima diferencia. España, Alemania e Inglaterra tienen el 96 % de
sus jugadores en las grandes ligas, y Francia, Suiza y Países Bajos también pasan del 80 %.
En cambio Curaçao, Panamá, Irán, Irak y Catar no tienen ningún jugador en ellas, y otras
como Jordania, Nueva Zelanda o Cabo Verde solo tienen uno. Estas selecciones juegan casi
todas en sus ligas locales o en ligas de su región.

Comparando con los Mundiales anteriores sí que se nota el cambio de formato. En 2018 y
2022 había 32 selecciones y alrededor de la mitad de los jugadores jugaba en las 5 grandes
ligas, un 52.3 % y un 50.2 %. En 2026, con 48 selecciones, el porcentaje baja al 38.9 %.
El número de jugadores de las grandes ligas ha subido de 417 a 485, pero mucho menos que
el total de jugadores, que pasa de 831 a 1248. Es decir, la mayoría de los jugadores nuevos
vienen de las selecciones que se han clasificado gracias a la ampliación, que tienen muy
pocos jugadores en las grandes ligas.

Hay que tener en cuenta que para las ligas hemos usado las plantillas de la temporada
2025/26, que es la que terminó justo antes del Mundial.
""")

# 7. Mapa de los estadios
with pestana3:
    st.header("7. Estadios del Mundial 2026")

    ronda = st.selectbox("Ronda", ["Todas"] + RONDAS)
    if ronda == "Todas":
        partidos_ronda = partidos.copy()
    else:
        partidos_ronda = partidos[partidos["ronda"] == ronda].copy()

    partidos_ronda["goles"] = partidos_ronda["marcador_local"] + partidos_ronda["marcador_visitante"]
    resumen = partidos_ronda.groupby("estadio").agg(
        partidos_jugados=("index_partido", "count"),
        goles_marcados=("goles", "sum")
    ).reset_index()
    mapa = resumen.merge(estadios[["estadio", "ciudad_partido", "latitud", "longitud"]], on="estadio")

    if len(mapa) == 0:
        st.warning("No hay partidos en esta ronda")
    else:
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
