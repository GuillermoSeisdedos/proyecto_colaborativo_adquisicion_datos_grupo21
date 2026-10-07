import pandas as pd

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
              "World cup venues": venues}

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

partidos["index_partido"] = matches["match_id"]
partidos["fecha_partido"] = matches["date"]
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
jugadores_aux = df_creados["Squads players"][["player_name", "player_id", "club_team", "market_value_eur", "caps"]].drop_duplicates(subset="player_id")
jugadores = jugadores.merge(jugadores_aux, on="player_id", how="left")
jugadores = jugadores.rename(columns={"club_team": "club_jugador",
                                      "market_value_eur": "valor_mercado",
                                      "caps": "partidos_seleccion",
                                      "team_name": "seleccion_nacional"})
jugadores["nombre_jugador"] = jugadores["player_name"]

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

#4

# De cara a la limpieza de datos, primero vamos a eliminar los duplicados de cada DataFrame
# Empezamos con una exploración inicial de los duplicados exactos de cada DataFrame
for nombre, df in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
    print(f"\n=== {nombre} ===")
    print(df[df.duplicated(keep=False)].sort_index())
    print(df[df.isna().any(axis=1)].sort_index())

# Vamos a eliminar los duplicados exactos de cada DataFrame
partidos = partidos.drop_duplicates(keep="first")
eventos = eventos.drop_duplicates(keep="first")
jugadores = jugadores.drop_duplicates(keep="first") # Aunque hemos visto que no hay duplicados exactos

eventos = eventos[eventos["minuto_evento"].between(0, 120)] # Limpieza de eventos con minutos fuera del rango 0-120, que son los imposibles en un partido, valores anómalos

for nombre, df in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
    conflictos = df[df.index.duplicated(keep=False)].sort_index()
    print(f"\n=== {nombre}: índice repetido con datos distintos ({len(conflictos)} filas) ===")
    print(conflictos)

# Ahora vamos a lidiar con valores nulos
for nombre, df in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
    nulos = df[df.isna().any(axis=1)]
    print(f"\n=== {nombre}: filas con algún nulo ({len(nulos)} filas) ===")
    print(df.count())
    print(nulos)

#if __name__ == "__main__":
    #exp_ini(partidos)
    # exp_ini(eventos)
    # exp_ini(jugadores)
    #for df_nombre in df_creados.keys():
    #   print(f"Exploración inicial de {df_nombre}")
    #    exp_ini(df_creados[df_nombre])


