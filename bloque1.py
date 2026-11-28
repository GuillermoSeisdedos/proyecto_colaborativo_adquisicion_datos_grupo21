import pandas as pd
import re
from sklearn.linear_model import LinearRegression

# 1

lineups = pd.read_csv("2026match_lineups.csv", sep=";")
register = pd.read_csv("2026match_register.csv", sep=";")
teams = pd.read_csv("2026nationalteams.csv", sep=",")
player_stats = pd.read_csv("2026player_stats.csv", sep=";")
squads_players = pd.read_csv("2026squads_and_players.csv", sep=";")
matches = pd.read_csv("matches_mundial2026.csv", sep=";")
tournament_stages = pd.read_csv("tournament_stages.csv", sep=",")
venues = pd.read_csv("worldcup_venues.csv", sep=";")
referees = pd.read_csv("index_referees.csv", sep=";")

df_creados = {"Match lineups": lineups, 
              "Match register": register, 
              "National teams":teams, 
              "Player stats": player_stats,
              "Squads players": squads_players, 
              "World cup matches": matches, 
              "Tournament stages": tournament_stages, 
              "World cup venues": venues,
              "Referees": referees}

def exp_ini(df) -> None:
    """Realiza una exploración inicial de un DataFrame."""

    print("=== DIMENSIONES ===")
    print(f"Filas: {df.shape[0]}")
    print(f"Columnas: {df.shape[1]}")
    print(f"Total de celdas: {df.size}")

    print("\n=== TIPOS DE DATOS ===")
    print(df.dtypes)

    print("\n=== PRIMEROS 5 REGISTROS ===")
    print(df.head())

    print("\n=== VALORES NULOS POR COLUMNA ===")
    print(df.isna().sum())

    print("\n=== FILAS DUPLICADAS ===")
    print(df.duplicated().sum())

    print("\n=== ESTADÍSTICAS DESCRIPTIVAS ===")
    print(df.describe(include="all"))


# 2

partidos = pd.DataFrame()
eventos = pd.DataFrame()
jugadores = pd.DataFrame()

# 3
def punto_3_crear():
    partidos = pd.DataFrame()
    eventos = pd.DataFrame()
    jugadores = pd.DataFrame()
    partidos["index_partido"] = matches["match_id"]
    partidos["fecha_partido"] = matches["date"]
    partidos["fecha_partido"] = partidos["fecha_partido"].replace({"06/12/2026": "12/06/2026","07/04/2026": "04/07/2026","07/11/2026": "11/07/2026"}) # Tres fechas que estaban mal en el dataset original que las hemos descubierto haciendo el apartado 6, ya que no se pudo jugar un partido el 6 de diciembre del 2026, sabiendo que ni ha llegado aún
    partidos["marcador_local"] = matches["home_score"]
    partidos["marcador_visitante"] = matches["away_score"]
    partidos["penalty_local"] = matches["home_penalty_score"]
    partidos["penalty_visitante"] = matches["away_penalty_score"]

    etapas_aux = tournament_stages[["stage_id", "stage_name"]].drop_duplicates()
    rondas_por_id = etapas_aux.set_index("stage_id")["stage_name"]
    partidos["ronda"] = matches["stage_id"].map(rondas_por_id)

    venues_aux = venues[["venue_id", "stadium_name", "city", "country"]].drop_duplicates(subset="venue_id")
    estadios_por_id = venues_aux.set_index("venue_id")["stadium_name"]
    ciudades_por_id = venues_aux.set_index("venue_id")["city"]
    paises_por_id = venues_aux.set_index("venue_id")["country"]
    partidos["estadio"] = matches["venue_id"].map(estadios_por_id)
    partidos["ciudad_partido"] = matches["venue_id"].map(ciudades_por_id)
    partidos["pais_partido"] = matches["venue_id"].map(paises_por_id)

    teams_aux = teams[["team_id", "team_name"]].drop_duplicates(subset="team_id")
    selecciones_por_id = teams_aux.set_index("team_id")["team_name"]
    partidos["seleccion_local"] = matches["home_team_id"].map(selecciones_por_id)
    partidos["seleccion_visitante"] = matches["away_team_id"].map(selecciones_por_id)

    referees_aux = referees[["referee_id", "name"]].drop_duplicates(subset="referee_id")
    arbitros_por_id = referees_aux.set_index("referee_id")["name"]
    partidos["arbitro_partido"] = matches["referee_id"].map(arbitros_por_id)
    # Corregimos las fechas que contienen el nombre del mes
    partidos["fecha_partido"] = partidos["fecha_partido"].replace({
    "14 de junio de 2026": "14/06/2026",
    "17 de junio de 2026": "17/06/2026",
    "20 de junio de 2026": "20/06/2026",
    "23 de junio de 2026": "23/06/2026",
    "26 de junio de 2026": "26/06/2026",
    "28 de junio de 2026": "28/06/2026",
    "3 de julio de 2026": "03/07/2026",
    "7 de julio de 2026": "07/07/2026"})
    # Las fechas con el año delante ("2026-06-13T19:00:00Z" y "20260613") las pasamos a dd/mm/aaaa,
    # porque con dayfirst=True se leerían con el día y el mes cambiados
    partidos["fecha_partido"] = partidos["fecha_partido"].str.replace(r"^(\d{4})-(\d{2})-(\d{2})T.*$", r"\3/\2/\1", regex=True)
    partidos["fecha_partido"] = partidos["fecha_partido"].str.replace(r"^(\d{4})(\d{2})(\d{2})$", r"\3/\2/\1", regex=True)
    partidos["fecha_partido"] = pd.to_datetime(partidos["fecha_partido"], errors="coerce",dayfirst=True,format="mixed")
    hubo_prorroga = matches["result_type"].isin(["Extra Time", "Penalties"])
    partidos["prorroga"] = hubo_prorroga.map({True: "SI", False: "NO"})
    partidos = partidos.set_index("index_partido")


    eventos = df_creados["Match register"].copy()
    eventos = eventos.rename(columns={"match_id": "index_partido", 
                                    "minute": "minuto_evento",
                                    "event_type": "tipo_evento",
                                    "event_id": "index_evento"})
    teams_aux = df_creados["National teams"][["team_id", "team_name"]].drop_duplicates(subset="team_id")
    players_aux = df_creados["Squads players"][["player_id", "player_name"]].drop_duplicates(subset="player_id")

    eventos = eventos.merge(teams_aux, on="team_id", how="left")
    eventos = eventos.merge(players_aux, on="player_id", how="left")
    eventos = eventos.rename(columns={"team_name": "seleccion_evento",
                                    "player_name": "nombre_jugador"}) 
    eventos = eventos[["index_evento", "minuto_evento", "index_partido", "nombre_jugador", "tipo_evento", "seleccion_evento"]]
    eventos = eventos.set_index("index_evento")

    jugadores = df_creados["Player stats"].copy()
    jugadores = jugadores.rename(columns={"player_name": "nombre_jugador",
                                        "position": "posicion",
                                        "goals_conceded": "goles_concedidos",
                                        "average_rating": "calificacion_media",
                                        "saves": "paradas",
                                        "yellow_cards": "tarjetas_amarillas",
                                        "red_cards": "tarjetas_rojas",
                                        "assists": "asistencias",
                                        "shots": "tiros",
                                        "matches_played": "partidos_jugados",
                                        "minutes_played": "minutos_jugados",
                                        "goals": "goles"})

    jugadores = jugadores.merge(teams_aux, on="team_id", how="left")
    jugadores_aux = df_creados["Squads players"][["player_id", "club_team", "market_value_eur", "caps"]].drop_duplicates(subset="player_id")
    jugadores = jugadores.merge(jugadores_aux, on="player_id", how="left")
    jugadores = jugadores.rename(columns={"club_team": "club_jugador",
                                        "market_value_eur": "valor_mercado",
                                        "caps": "partidos_seleccion",
                                        "team_name": "seleccion_nacional"})

    jugadores = jugadores[[
        "nombre_jugador",
        "seleccion_nacional",
        "club_jugador",
        "partidos_seleccion",
        "posicion",
        "valor_mercado",
        "partidos_jugados",
        "minutos_jugados",
        "goles",
        "asistencias",
        "tiros",
        "tarjetas_amarillas",
        "tarjetas_rojas",
        "paradas",
        "goles_concedidos",
        "calificacion_media"
    ]]
    jugadores = jugadores.set_index("nombre_jugador")
    return (partidos, jugadores, eventos)


def punto_4_5_6_7_limpiar(partidos, jugadores, eventos) -> tuple:
    # 4

    # De cara a la limpieza de datos
    # Empezamos con una exploración inicial de los duplicados exactos y nulos de cada DataFrame
    for nombre, df in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
        print(f"\n=== {nombre} ===")
        print(df[df.duplicated(keep=False)].sort_index())
        print(df[df.isna().any(axis=1)].sort_index())

    # Primero vamos a eliminar los duplicados de cada DataFrame
    # Vamos a eliminar los duplicados exactos de cada DataFrame

    partidos = partidos.drop_duplicates(keep="first")
    eventos = eventos.drop_duplicates(keep="first")
    jugadores = jugadores.drop_duplicates(keep="first") # Aunque hemos visto que no hay duplicados exactos


    # Ahora vamos a lidiar con valores nulos

    # Limpiar eventos
    eventos = eventos[eventos["minuto_evento"].between(0, 121) | eventos["minuto_evento"].isna()] # Limpieza de eventos con minutos fuera del rango 0-120, que son los imposibles en un partido, valores anómalos. Minuto 121 usando para penalty shootout. Conserv los nulos para luego imputarlos
    eventos = eventos.dropna(subset=["index_partido", "tipo_evento"]) # Si un evento no tienen index ni tipo de evento, lo considero nulo. Conservo minuto_evento para luego imputarlo

    # Limpiar jugadores
    mask = jugadores["posicion"] != "GK"
    jugadores.loc[mask, ["goles_concedidos", "paradas"]] = 0
    # De cara a limpiar los valores "Nan" de jugadores de la siguientes secciones, asumimos que no existe información porque no han pasado y las cambiamos por 0
    columnas_jugadores = ["goles","asistencias","tiros","tarjetas_amarillas","tarjetas_rojas"]
    jugadores[columnas_jugadores] = (jugadores[columnas_jugadores].fillna(0))


    # Limpiar partidos
    partidos = partidos.dropna(subset=["fecha_partido", "seleccion_local", "seleccion_visitante"]) # Elimino si falta información esencial
    partidos = partidos[(partidos["marcador_local"] >= 0) & (partidos["marcador_visitante"] >= 0)] # Elimino si existe algún marcador negativo
    partidos["arbitro_partido"] = (partidos["arbitro_partido"].fillna("Desconocido")) # Hay un arbitro que sale como nulo así que lo cambiamos por "Desconocido"
    partidos[["penalty_local", "penalty_visitante"]] = (partidos[["penalty_local", "penalty_visitante"]].fillna(0)) # Para valores de penaltis como "Nan" asumimos también que es que no han tenido lugar y los cambiamos por 0


    # Hago una comprobación final

    for nombre, df in [
        ("partidos", partidos),
        ("eventos", eventos),
        ("jugadores", jugadores)
    ]:
        print(f"\n=== {nombre.upper()} DESPUÉS DE LA LIMPIEZA ===")
        print(f"Filas: {len(df)}")
        print(f"Duplicados exactos: {df.duplicated().sum()}")
        print("Valores nulos por columna:")
        print(df.isna().sum())
    print("En jugadores, tenemos muchos valores nulos en valor_mercado y calificación_media, no podemos lidiar con ellos ya que seguramente la FIFA no disponga de esos datos, así que los dejamos sin tratar ya que realmente nos faltan")
    print("En eventos no he limpiado entero el dataframe de eventos ya que luego lo vamos a imputar")

    # 5

    print("En el apartado #4 ya he lidiado con los valores anómalos de el dataset eventos")
    print("Ya he lidiado con minutos fuera del rango 0 a 120 minutos o si es minuto 121 y es un penalty shootout además de eliminar aquellos eventos sin index ni tipo de evento")
    print("\n=== TIPOS DE DATOS de EVENTOS ===")
    print(eventos.dtypes)
    print("Ahora vamos a ver los tipos de evento únicos en el dataframe")
    print(eventos["tipo_evento"].dropna().unique())
    print("Vemos que todos están dentro de los posibles, así que no es necesario hacer una mayor limpieza")

    # 6

    # Actualmente, las fechas del partido son: año-mes-día hora:hora:hora
    expresion_regular = r"(\d{4})-(\d{2})-(\d{2})"
    meses = {1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio", 7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre"}

    # Pasamos la columna a tipo texto para poder guardar la fecha con el nombre del mes
    partidos["fecha_partido"] = partidos["fecha_partido"].astype(object)
    for indice in partidos.index:
        texto = str(partidos.loc[indice]["fecha_partido"])
        coincidencia = re.search(expresion_regular, texto)
        if coincidencia:
            año, mes, dia = coincidencia.groups()
            mes = meses[int(mes)]
            partidos.loc[indice, "fecha_partido"] = f"{dia}/{mes}/{año}"
    print(partidos["fecha_partido"]) # Gracias a la solución de la fecha, solucionamos un problema del apartado 3

    # 7

    # Valor de mercado, imputación por media, de jugadores de la misma selección
    media_seleccion = jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean")
    jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(media_seleccion)
    print(f"Valores nulos de valor_mercado después de la imputación: {jugadores['valor_mercado'].isna().sum()}") # Comprobación de correcta imputación

    # Calificacion media, imputación por regresión basada en correlación de goles, asistencias, tarjetas amarillas y rojas, paradas o goles concebidos (GK o no GK)
    columnas_jugadores = ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas", "paradas", "goles_concedidos"]
    jugadores[columnas_jugadores] = (jugadores[columnas_jugadores].fillna(0))
    columnas_gk = ["paradas", "goles_concedidos"]
    columnas_no_gk = ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas"]

    for posicion, columnas in [("GK", columnas_gk),("NO_GK", columnas_no_gk)]:
        if posicion == "GK":
            mascara_grupo = jugadores["posicion"] == "GK"
        else:
            mascara_grupo = jugadores["posicion"] != "GK"

        grupo = jugadores[mascara_grupo]

        entrenamiento = grupo.dropna(subset=["calificacion_media"])

        mascara_faltantes = (mascara_grupo & jugadores["calificacion_media"].isna())

        modelo = LinearRegression().fit(
            entrenamiento[columnas],
            entrenamiento["calificacion_media"])

        jugadores.loc[mascara_faltantes,"calificacion_media"] = modelo.predict(jugadores.loc[mascara_faltantes, columnas])
    print(f"Valores nulos de calificacion_media después de la imputación: {jugadores['calificacion_media'].isna().sum()}") # Comprobación de correcta imputación

    # Imputación por interpolación para minuto_evento en eventos
    eventos["minuto_evento"] = (eventos.groupby("index_partido")["minuto_evento"].transform(lambda s: s.interpolate("linear").bfill()))
    print(f"Valores nulos de minuto_evento después de la imputación: {eventos['minuto_evento'].isna().sum()}") # Comprobación de correcta imputación
    return (partidos, jugadores, eventos)
