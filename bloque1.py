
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
    with open(archivo, "r", encoding="utf-8") as f:
        contenido = f.read()
        print(f"Contenido del archivo {archivo}:")
        print(contenido)
        print("\n" + "="*50 + "\n")