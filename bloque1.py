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

for df_nombre in df_creados.keys():
    print(f"Exploración inicial de {df_nombre}")
    exp_ini(df_creados[df_nombre])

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



eventos.index = df_creados["Match register"].index
eventos.index.name = "index_evento"

jugadores.index.name = "nombre_jugador"