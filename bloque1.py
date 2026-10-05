import pandas as pd

# Ejercicio 1
archivos_csv = [
    "2001eurocopa_fem_stats.csv",
    "2026match_lineups.csv",
    "2026match_register.csv",
    "2026nationalteams.csv",
    "2026player_stats.csv",
    "2026squads_and_players.csv",
    "index_referees.csv",
    "matches_mundial202.csv",
    "matches_mundial2026.csv",
    "tournament_stages.csv",
    "worldcup_venues.csv",
]

for archivo in archivos_csv:
    df = pd.read_csv(archivo, sep=None, engine="python", encoding="utf-8-sig") # Uso engine python para que detecte automáticamente el separador
    print(f"Vamos a analizar el contenido del siguiente archivo csv: {archivo}")
    print(f"Filas: {df.shape[0]}, Columnas: {df.shape[1]}")
    print("Columnas:")
    for elementos in df.columns:
        print(f" - {elementos} - Tipo de dato: {df[elementos].dtype}")
    print("Primeras 5 filas del archivo:")
    print(df.head())
    print("-" * 100)
 