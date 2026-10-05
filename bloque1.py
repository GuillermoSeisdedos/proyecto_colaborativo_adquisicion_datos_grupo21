import pandas as pd
lineups = pd.read_csv("2026match_lineups.csv", sep=";")
register = pd.read_csv("2026match_register.csv", sep=";")
teams = pd.read_csv("2026nationalteams.csv", sep=";")
player_stats = pd.read_csv("2026player_stats.csv", sep=";")
squads_players = pd.read_csv("2026squads_and_players.csv", sep=";")
matches = pd.read_csv("matches_mundial2026.csv", sep=";")
tournament_stages = pd.read_csv("tournament_stages.csv", sep=";")
venues = pd.read_csv("worldcup_venues.csv", sep=";")

df_creados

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

