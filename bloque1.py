"""
BLOQUE 1 - Recopilación, limpieza y tratamiento de los datasets del Mundial 2026.
Proyecto Colaborativo de Adquisición y Visualización de Datos - Grupo 21
Mateo Rattazzi Aranda y Guillermo Seisdedos Rico

Ejecución (desde cualquier carpeta):
    python bloque1.py        (o python main.py)

El script sigue los 8 apartados del enunciado:
    1) Importa los 9 CSV y hace una exploración inicial de cada uno.
    2-3) Crea los DataFrames partidos, eventos y jugadores con exactamente las
         columnas, etiquetas e índices pedidos.
    4-5) Trata duplicados, nulos y valores anómalos (justificado en cada paso).
    6) Reconstruye fecha_partido con expresiones regulares.
    7) Imputa valor_mercado (media de la selección), calificacion_media
       (regresión, porteros y jugadores de campo por separado) y minuto_evento
       (interpolación dentro de cada partido).
    8) Exporta partidosWC26.xlsx, eventosWC26.xlsx y jugadoresWC2026.xlsx.

Decisión general: los valores categóricos (selecciones, posiciones GK/DEF/MID/FWD,
rondas) se mantienen en inglés, tal y como vienen en los datos originales. El
enunciado fija los nombres de las columnas; los valores en español que aparecen
("Alemania", "portero") son ejemplos. Mantenerlos en inglés permite cruzar
directamente con la API de football-data (Bloque 4) y con el cuadro de mando de
Power BI (Bloque 3) sin tablas de traducción.
"""

import re
from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression

# Todas las rutas son relativas a la carpeta del script, así funciona
# independientemente de desde dónde se lance.
CARPETA = Path(__file__).resolve().parent

# Fechas en las que se jugó el Mundial 2026 (del partido inaugural a la final).
# Se usan para validar las fechas reconstruidas y para resolver las fechas
# numéricas ambiguas (06/12/2026 puede ser 6 de diciembre o 12 de junio).
INICIO_TORNEO = pd.Timestamp("2026-06-11")
FIN_TORNEO = pd.Timestamp("2026-07-19")

# Minuto máximo de un evento según el tipo de partido:
# - Sin prórroga: 90 minutos + descuento. Tomamos 15 minutos de margen porque en
#   Qatar 2022 ya hubo descuentos de 90+13 y 90+14; el mayor minuto observado en
#   partidos sin prórroga es 103 (una revisión VAR), que es posible.
# - Con prórroga: 120 minutos.
# - Tanda de penaltis: el dataset registra todos sus lanzamientos en el minuto 121.
MINUTO_MAX_SIN_PRORROGA = 105
MINUTO_MAX_CON_PRORROGA = 120
MINUTO_TANDA = 121

TIPOS_EVENTO = ["Goal", "Assist", "Yellow Card", "Red Card", "VAR Review",
                "Penalty Shootout Goal", "Penalty Shootout Miss"]
TIPOS_TANDA = ["Penalty Shootout Goal", "Penalty Shootout Miss"]

COLUMNAS_PARTIDOS = ["fecha_partido", "ronda", "estadio", "ciudad_partido", "pais_partido",
                     "seleccion_local", "seleccion_visitante", "marcador_local",
                     "marcador_visitante", "prorroga", "penalty_local", "penalty_visitante",
                     "arbitro_partido"]
COLUMNAS_JUGADORES = ["seleccion_nacional", "club_jugador", "partidos_seleccion", "posicion",
                      "valor_mercado", "partidos_jugados", "minutos_jugados", "goles",
                      "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas", "paradas",
                      "goles_concedidos", "calificacion_media"]
COLUMNAS_EVENTOS = ["minuto_evento", "index_partido", "nombre_jugador", "tipo_evento",
                    "seleccion_evento"]


# =============================================================================
# 1) IMPORTACIÓN Y EXPLORACIÓN INICIAL
# =============================================================================

def cargar_csv():
    """Importa los 9 CSV del paquete datasetsWC26 (cada uno con su separador)."""
    def leer(nombre, sep):
        return pd.read_csv(CARPETA / nombre, sep=sep)

    return {
        "Match lineups": leer("2026match_lineups.csv", ";"),
        "Match register": leer("2026match_register.csv", ";"),
        "National teams": leer("2026nationalteams.csv", ","),
        "Player stats": leer("2026player_stats.csv", ";"),
        "Squads players": leer("2026squads_and_players.csv", ";"),
        "World cup matches": leer("matches_mundial2026.csv", ";"),
        "Tournament stages": leer("tournament_stages.csv", ","),
        "World cup venues": leer("worldcup_venues.csv", ";"),
        "Referees": leer("index_referees.csv", ";"),
    }


def exploracion_inicial(nombre, df):
    """Muestra tamaño, tipos, primeras filas, nulos, duplicados y estadísticos."""
    print(f"\n{'=' * 70}\nEXPLORACIÓN INICIAL: {nombre}\n{'=' * 70}")
    print(f"Filas: {df.shape[0]} | Columnas: {df.shape[1]} | Celdas: {df.size}")
    print("\n--- Tipos de datos ---")
    print(df.dtypes)
    print("\n--- Primeros 5 registros ---")
    print(df.head())
    print("\n--- Valores nulos por columna ---")
    print(df.isna().sum())
    print(f"\n--- Filas duplicadas exactas: {df.duplicated().sum()} ---")
    print("\n--- Estadísticos descriptivos ---")
    print(df.describe(include="all"))


# =============================================================================
# 2-3) CREACIÓN DE LOS DATAFRAMES partidos, eventos Y jugadores
# =============================================================================

def tabla_traduccion(df, clave, valor):
    """Devuelve una Serie clave -> valor sin claves repetidas.

    Varias tablas auxiliares (estadios, rondas, árbitros) tienen filas
    duplicadas; nos quedamos con la primera aparición de cada clave.
    """
    return df.drop_duplicates(subset=clave).set_index(clave)[valor]


def nombres_limpios(stats, squads):
    """Construye el nombre correcto de cada jugador (por player_id).

    Ninguno de los dos datasets con nombres es fiable por sí solo:
    - En 2026player_stats.csv más de 100 nombres tienen un problema de
      codificación (mojibake: "JosŽ Raœl Rangel" en lugar de "José Raúl Rangel").
    - En 2026squads_and_players.csv algunos nombres están truncados: "Mc" en
      lugar de "Scott McTominay" o "Weston McKennie" (7 jugadores).
    Regla: usamos el nombre de squads (bien codificado) salvo cuando es un
    fragmento más corto contenido en el nombre de player_stats, en cuyo caso
    usamos este último. Así jugadores y eventos usan exactamente los mismos
    nombres.
    """
    nombre_squads = tabla_traduccion(squads, "player_id", "player_name").str.strip()
    nombre_stats = tabla_traduccion(stats, "player_id", "player_name").str.strip()
    nombre_stats = nombre_stats.reindex(nombre_squads.index)

    truncado = pd.Series([isinstance(completo, str) and len(corto) < len(completo) and corto in completo
                          for corto, completo in zip(nombre_squads, nombre_stats)], index=nombre_squads.index)
    nombres = nombre_squads.where(~truncado, nombre_stats)

    mal_codificado = (nombre_squads != nombre_stats) & ~truncado
    print(f"Nombres mal codificados en player_stats (se usa el de squads): {mal_codificado.sum()}")
    print(f"Nombres truncados en squads (se usa el de player_stats): {truncado.sum()}")
    return nombres


def crear_dataframes(datos):
    """Crea partidos, eventos y jugadores con las columnas del enunciado.

    En este paso solo se seleccionan y renombran columnas cruzando los datasets
    por sus identificadores. La limpieza se hace después.
    """
    matches = datos["World cup matches"]
    equipos = tabla_traduccion(datos["National teams"], "team_id", "team_name")
    nombres = nombres_limpios(datos["Player stats"], datos["Squads players"])

    # --- partidos -------------------------------------------------------------
    venues = datos["World cup venues"]
    partidos = pd.DataFrame({
        "index_partido": matches["match_id"],
        # Se guarda el texto original; se reconstruye con regex en el apartado 6
        "fecha_partido": matches["date"],
        "ronda": matches["stage_id"].map(tabla_traduccion(datos["Tournament stages"], "stage_id", "stage_name")),
        "estadio": matches["venue_id"].map(tabla_traduccion(venues, "venue_id", "stadium_name")),
        "ciudad_partido": matches["venue_id"].map(tabla_traduccion(venues, "venue_id", "city")),
        "pais_partido": matches["venue_id"].map(tabla_traduccion(venues, "venue_id", "country")),
        "seleccion_local": matches["home_team_id"].map(equipos),
        "seleccion_visitante": matches["away_team_id"].map(equipos),
        "marcador_local": matches["home_score"],
        "marcador_visitante": matches["away_score"],
        # Hubo prórroga si el partido acabó tras la prórroga ("AET") o en penaltis
        # (a la tanda solo se llega después de jugar la prórroga)
        "prorroga": matches["result_type"].isin(["AET", "Penalties"]).map({True: "SI", False: "NO"}),
        "penalty_local": matches["home_penalty_score"],
        "penalty_visitante": matches["away_penalty_score"],
        "arbitro_partido": matches["referee_id"].map(tabla_traduccion(datos["Referees"], "referee_id", "name")),
    })

    # --- eventos --------------------------------------------------------------
    registro = datos["Match register"]
    eventos = pd.DataFrame({
        "index_evento": registro["event_id"],
        "minuto_evento": registro["minute"],
        "index_partido": registro["match_id"],
        "nombre_jugador": registro["player_id"].map(nombres),
        "tipo_evento": registro["event_type"],
        # El equipo del evento es el que se beneficia de él. Coincide con la
        # selección del jugador salvo en los 14 goles en propia puerta del
        # dataset (el jugador es del rival). Se mantiene el team_id del
        # registro para que los goles cuadren con el marcador del partido.
        "seleccion_evento": registro["team_id"].map(equipos),
    })

    # --- jugadores ------------------------------------------------------------
    stats = datos["Player stats"]
    squads = datos["Squads players"].drop_duplicates(subset="player_id").set_index("player_id")
    jugadores = pd.DataFrame({
        "nombre_jugador": stats["player_id"].map(nombres),
        "seleccion_nacional": stats["team_id"].map(equipos),
        "club_jugador": stats["player_id"].map(squads["club_team"]),
        "partidos_seleccion": stats["player_id"].map(squads["caps"]),
        "posicion": stats["position"],
        "valor_mercado": stats["player_id"].map(squads["market_value_eur"]),
        "partidos_jugados": stats["matches_played"],
        "minutos_jugados": stats["minutes_played"],
        "goles": stats["goals"],
        "asistencias": stats["assists"],
        "tiros": stats["shots"],
        "tarjetas_amarillas": stats["yellow_cards"],
        "tarjetas_rojas": stats["red_cards"],
        "paradas": stats["saves"],
        "goles_concedidos": stats["goals_conceded"],
        "calificacion_media": stats["average_rating"],
    })

    return partidos, eventos, jugadores


# =============================================================================
# 4-5) LIMPIEZA: DUPLICADOS, NULOS Y VALORES ANÓMALOS
# =============================================================================

def limpiar_textos(df):
    """Quita espacios sobrantes en las columnas de texto (p. ej. 'Quarter-finals ')."""
    df = df.copy()
    for columna in df.select_dtypes(include="object").columns:
        df[columna] = df[columna].str.strip()
    return df


def limpiar_partidos(partidos):
    """Duplicados, textos, penaltis anómalos y nulos de partidos."""
    print("\n--- Limpieza de partidos ---")
    filas = len(partidos)

    # Duplicados: matches_mundial2026.csv tiene 110 filas para 104 partidos; las
    # 6 filas sobrantes repiten un match_id con los mismos datos. Se conserva
    # una fila por partido.
    partidos = partidos.drop_duplicates(subset="index_partido", keep="first")
    print(f"Partidos duplicados eliminados: {filas - len(partidos)}")

    partidos = limpiar_textos(partidos)
    # El país del estadio viene como código (MEX, CAN, USA) pero un estadio
    # aparece como "usa": se unifica en mayúsculas
    partidos["pais_partido"] = partidos["pais_partido"].str.upper()

    # Penaltis: los 4 partidos decididos en la tanda tienen los penaltis
    # multiplicados por 10 (30-40, 20-30...), algo imposible en una tanda. Al
    # contar los "Penalty Shootout Goal" del registro de eventos sale 3-4, 2-4 y
    # 4-3 en tres de ellos, es decir, el valor real dividido entre 10.
    tanda = partidos["penalty_local"].notna()
    anomalos = tanda & ((partidos["penalty_local"] > 10) | (partidos["penalty_visitante"] > 10))
    partidos.loc[anomalos, ["penalty_local", "penalty_visitante"]] /= 10
    print(f"Partidos con penaltis multiplicados por 10 corregidos: {anomalos.sum()}")

    # Nulos en penaltis: solo los partidos con tanda tienen valor; el
    # enunciado pide 0 cuando no aplica.
    partidos[["penalty_local", "penalty_visitante"]] = partidos[["penalty_local", "penalty_visitante"]].fillna(0)

    # Nulo en árbitro: el partido 53 no tiene referee_id en el CSV y no hay
    # forma de deducirlo de otros datasets, así que se marca como no disponible
    # (no se elimina el partido porque el resto de sus datos son válidos).
    print(f"Partidos sin árbitro: {partidos['arbitro_partido'].isna().sum()}")
    partidos["arbitro_partido"] = partidos["arbitro_partido"].fillna("No disponible")

    # Marcadores negativos o nulos serían anómalos: se comprueba que no hay
    assert partidos[["marcador_local", "marcador_visitante"]].ge(0).all().all()

    columnas_enteras = ["marcador_local", "marcador_visitante", "penalty_local", "penalty_visitante"]
    partidos[columnas_enteras] = partidos[columnas_enteras].astype(int)
    partidos["index_partido"] = partidos["index_partido"].astype(int)
    return partidos.set_index("index_partido").sort_index()


def limpiar_eventos(eventos, partidos):
    """Duplicados, minutos anómalos y tipos de evento incoherentes (apartados 4 y 5).

    Los eventos sin minuto NO se eliminan: se imputan en el apartado 7.
    """
    print("\n--- Limpieza de eventos ---")

    # Filas vacías: 15 filas no tienen partido, tipo, equipo ni jugador (solo
    # un id). No aportan información, así que se eliminan.
    vacias = eventos["index_partido"].isna() & eventos["tipo_evento"].isna()
    eventos = eventos[~vacias].copy()
    print(f"Filas vacías eliminadas: {vacias.sum()}")

    eventos = limpiar_textos(eventos)
    # Mismo evento escrito de dos formas: se unifica "Review VAR" -> "VAR Review"
    eventos["tipo_evento"] = eventos["tipo_evento"].replace({"Review VAR": "VAR Review"})

    # Minutos anómalos (fuera de 0-121):
    # - Los 5 negativos (-1, -2, -5, -10, -45) son eventos únicos con el minuto
    #   corrupto. Uno de ellos es un gol (partido 16) sin el cual el número de
    #   goles no cuadra con el marcador. Por eso se excluye el VALOR del minuto
    #   (pasa a nulo y se imputa) y no el evento.
    # - Los 5 mayores de 121 (301, 350, 420, 500, 999) son copias corruptas de
    #   eventos que ya están en el registro con el mismo event_id y un minuto
    #   válido. Se eliminan al quitar los duplicados por event_id.
    negativos = eventos["minuto_evento"] < 0
    eventos.loc[negativos, "minuto_evento"] = None
    print(f"Minutos negativos convertidos en nulos para imputarlos: {negativos.sum()}")

    # Duplicados: hay filas repetidas al final del CSV con el mismo event_id
    # (copias exactas o con el minuto corrupto). Se conserva la primera
    # aparición, que es la original y tiene el minuto válido.
    filas = len(eventos)
    eventos = eventos.drop_duplicates(subset="index_evento", keep="first")
    print(f"Eventos duplicados (mismo event_id) eliminados: {filas - len(eventos)}")
    assert eventos["minuto_evento"].dropna().between(0, MINUTO_TANDA).all()

    eventos["index_evento"] = eventos["index_evento"].astype(int)
    eventos["index_partido"] = eventos["index_partido"].astype(int)
    eventos = eventos.set_index("index_evento").sort_index()

    # Consistencia de tipos de evento
    tipo = eventos["tipo_evento"]
    prorroga = eventos["index_partido"].map(partidos["prorroga"])
    hubo_tanda = eventos["index_partido"].map(partidos["penalty_local"] + partidos["penalty_visitante"] > 0)
    es_tanda = tipo.isin(TIPOS_TANDA)
    minuto = eventos["minuto_evento"]

    incoherente = pd.Series(False, index=eventos.index)
    # a) Tipos que no son de la lista de eventos posibles
    incoherente |= ~tipo.isin(TIPOS_EVENTO)
    # b) Lanzamientos de tanda en partidos que no se decidieron por penaltis
    incoherente |= es_tanda & ~hubo_tanda
    # c) Eventos de juego después del final del partido (minuto > 90+15 sin
    #    prórroga o > 120 con prórroga) y lanzamientos de tanda fuera del 121
    tope = prorroga.map({"NO": MINUTO_MAX_SIN_PRORROGA, "SI": MINUTO_MAX_CON_PRORROGA})
    incoherente |= ~es_tanda & (minuto > tope)
    incoherente |= es_tanda & minuto.notna() & (minuto != MINUTO_TANDA)
    # d) Asistencias sin gol: en el registro cada asistencia va justo después
    #    del gol que la origina (event_id del gol + 1, mismo partido y equipo).
    #    Una asistencia sin ese gol no es coherente.
    anterior = eventos.reindex(eventos.index - 1)
    anterior.index = eventos.index
    asistencia_sin_gol = (tipo == "Assist") & ~(
        (anterior["tipo_evento"] == "Goal")
        & (anterior["index_partido"] == eventos["index_partido"])
        & (anterior["seleccion_evento"] == eventos["seleccion_evento"]))
    incoherente |= asistencia_sin_gol

    print(f"Eventos incoherentes eliminados: {incoherente.sum()}")
    eventos = eventos[~incoherente]
    print(f"Eventos sin minuto que se conservan para imputar: {eventos['minuto_evento'].isna().sum()}")
    return eventos


def limpiar_jugadores(jugadores):
    """Duplicados, nulos estructurales y valores anómalos de jugadores."""
    print("\n--- Limpieza de jugadores ---")
    jugadores = limpiar_textos(jugadores)

    # Duplicados: no hay jugadores repetidos (player_id único). Los dos "Ali
    # Ahmed" son jugadores distintos (Canadá, delantero; Arabia Saudí,
    # portero), así que se conservan los dos aunque compartan nombre.
    print(f"Duplicados exactos: {jugadores.duplicated().sum()}")
    print(f"Nombres repetidos (jugadores distintos): {jugadores['nombre_jugador'].duplicated().sum()}")

    jugo = jugadores["minutos_jugados"] > 0

    # Nulos estructurales: goles, asistencias y tarjetas solo faltan en los 213
    # jugadores que no han jugado ningún minuto, así que su valor real es 0.
    sin_jugar = ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas"]
    assert jugadores.loc[jugo, sin_jugar].notna().all().all()
    jugadores[sin_jugar] = jugadores[sin_jugar].fillna(0)

    # Paradas y goles concedidos solo se registran para porteros. En el resto de
    # posiciones el nulo significa "no aplica", que equivale a 0.
    portero = jugadores["posicion"] == "GK"
    assert jugadores.loc[portero, ["paradas", "goles_concedidos"]].notna().all().all()
    jugadores[["paradas", "goles_concedidos"]] = jugadores[["paradas", "goles_concedidos"]].fillna(0)

    # Tiros: faltan en 213 jugadores que no han jugado (valor real 0) y en 107
    # que sí han jugado. A estos no se les puede poner 0 (algunos han marcado),
    # así que se imputan con la media de tiros por minuto de su posición
    # multiplicada por sus minutos, y nunca por debajo de sus goles.
    jugadores.loc[~jugo, "tiros"] = jugadores.loc[~jugo, "tiros"].fillna(0)
    faltan_tiros = jugo & jugadores["tiros"].isna()
    con_tiros = jugo & jugadores["tiros"].notna()
    tiros_por_minuto = (jugadores[con_tiros]["tiros"] / jugadores[con_tiros]["minutos_jugados"]).groupby(
        jugadores[con_tiros]["posicion"]).mean()
    estimacion = (jugadores.loc[faltan_tiros, "posicion"].map(tiros_por_minuto)
                  * jugadores.loc[faltan_tiros, "minutos_jugados"]).round()
    jugadores.loc[faltan_tiros, "tiros"] = estimacion.combine(jugadores.loc[faltan_tiros, "goles"], max)
    print(f"Tiros imputados (media de tiros/minuto de su posición): {faltan_tiros.sum()}")

    # Valores anómalos que se convierten en nulos para imputarlos en el apartado 7:
    # - calificacion_media = 0 en 18 jugadores que sí han jugado. Ningún jugador
    #   que juega tiene una nota de 0 (el resto de notas va de 3,7 a 8,8).
    # - valor_mercado = 0 en un jugador: todos los futbolistas del Mundial
    #   tienen un valor de mercado positivo, así que es un dato no registrado.
    nota_cero = jugadores["calificacion_media"] == 0
    jugadores.loc[nota_cero, "calificacion_media"] = None
    valor_cero = jugadores["valor_mercado"] == 0
    jugadores.loc[valor_cero, "valor_mercado"] = None
    print(f"Calificaciones 0 convertidas en nulo: {nota_cero.sum()} | Valores de mercado 0 convertidos en nulo: {valor_cero.sum()}")

    enteras = ["partidos_seleccion", "partidos_jugados", "minutos_jugados", "goles", "asistencias", "tiros",
               "tarjetas_amarillas", "tarjetas_rojas", "paradas", "goles_concedidos"]
    jugadores[enteras] = jugadores[enteras].astype(int)
    return jugadores.set_index("nombre_jugador")


# =============================================================================
# 6) RECONSTRUCCIÓN DE fecha_partido CON EXPRESIONES REGULARES
# =============================================================================

MESES = {
    # Inglés (nombre completo y abreviatura)
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7,
    "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9,
    "oct": 10, "nov": 11, "dec": 12,
    # Español (nombre completo y abreviatura)
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
    "ene": 1, "abr": 4, "ago": 8, "dic": 12,
}

# Un patrón por cada formato que aparece en el CSV. Los grupos con nombre indican
# qué parte es el día (d), el mes (m, número o nombre) y el año (a).
PATRONES_FECHA = [
    ("aaaa-mm-ddThh:mm:ssZ", r"^(?P<a>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})T\d{2}:\d{2}:\d{2}Z$"),
    ("aaaammdd",             r"^(?P<a>\d{4})(?P<m>\d{2})(?P<d>\d{2})$"),
    ("dd.mm.aaaa",           r"^(?P<d>\d{1,2})\.(?P<m>\d{1,2})\.(?P<a>\d{4})$"),
    ("mm-dd-aaaa",           r"^(?P<m>\d{1,2})-(?P<d>\d{1,2})-(?P<a>\d{4})$"),
    ("dd-mes-aa",            r"^(?P<d>\d{1,2})-(?P<m>[A-Za-z]+)-(?P<a>\d{2})$"),
    ("dd Month aaaa",        r"^(?P<d>\d{1,2}) (?P<m>[A-Za-z]+) (?P<a>\d{4})$"),
    ("Month dd, aaaa",       r"^(?P<m>[A-Za-z]+) (?P<d>\d{1,2}), (?P<a>\d{4})$"),
    ("Mon dd aaaa",          r"^(?P<m>[A-Za-z]+) (?P<d>\d{1,2}) (?P<a>\d{4})$"),
    ("d de mes de aaaa",     r"^(?P<d>\d{1,2}) de (?P<m>[a-záéíóú]+) de (?P<a>\d{4})$"),
    # Fechas con barras: pueden ser dd/mm o mm/dd (se resuelve en fecha_desde_texto)
    ("nn/nn/aaaa",           r"^(?P<x>\d{1,2})/(?P<y>\d{1,2})/(?P<a>\d{4})$"),
]


def dentro_del_torneo(fecha):
    return fecha is not None and INICIO_TORNEO <= fecha <= FIN_TORNEO


def crear_fecha(anio, mes, dia):
    """Devuelve un Timestamp o None si la combinación no es una fecha válida."""
    try:
        return pd.Timestamp(year=anio, month=mes, day=dia)
    except ValueError:
        return None


def fecha_desde_texto(texto):
    """Identifica el patrón de una fecha con regex y devuelve (Timestamp, patrón)."""
    texto = str(texto).strip()
    for nombre, patron in PATRONES_FECHA:
        encontrado = re.match(patron, texto, flags=re.IGNORECASE)
        if not encontrado:
            continue
        partes = encontrado.groupdict()
        anio = int(partes["a"])
        if anio < 100:  # año con dos cifras (13-jun-26)
            anio += 2000

        if nombre == "nn/nn/aaaa":
            x, y = int(partes["x"]), int(partes["y"])
            dd_mm = crear_fecha(anio, y, x)
            mm_dd = crear_fecha(anio, x, y)
            # Si solo una interpretación cae dentro del Mundial, es la correcta.
            # Así se corrigen 06/12/2026, 07/04/2026 y 07/11/2026, que leídas
            # como dd/mm serían diciembre, abril y noviembre (imposibles).
            if dentro_del_torneo(dd_mm) or not dentro_del_torneo(mm_dd):
                return dd_mm, nombre + " (dd/mm)"
            return mm_dd, nombre + " (mm/dd)"

        mes = partes["m"]
        mes = int(mes) if mes.isdigit() else MESES.get(mes.lower())
        if mes is None:
            return None, nombre
        return crear_fecha(anio, mes, int(partes["d"])), nombre
    return None, "sin patrón"


def reconstruir_fechas(partidos):
    """Aplica fecha_desde_texto a cada partido y valida el resultado."""
    print("\n--- Reconstrucción de fecha_partido con expresiones regulares ---")
    resultado = partidos["fecha_partido"].map(fecha_desde_texto)
    patrones = resultado.str[1]
    print("Partidos por patrón de fecha encontrado:")
    print(patrones.value_counts())

    partidos["fecha_partido"] = pd.to_datetime(resultado.str[0])
    assert partidos["fecha_partido"].notna().all(), "Hay fechas que no encajan con ningún patrón"
    assert partidos["fecha_partido"].between(INICIO_TORNEO, FIN_TORNEO).all(), "Fechas fuera del Mundial"
    print(f"Todas las fechas reconstruidas entre {partidos['fecha_partido'].min():%d/%m/%Y} "
          f"y {partidos['fecha_partido'].max():%d/%m/%Y}")
    return partidos


# =============================================================================
# 7) IMPUTACIÓN DE DATOS FALTANTES
# =============================================================================

def imputar_valor_mercado(jugadores):
    """Imputación por la media de los jugadores de la misma selección."""
    faltan = jugadores["valor_mercado"].isna().sum()
    media_seleccion = jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean")
    jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(media_seleccion).round(4)
    assert jugadores["valor_mercado"].notna().all()
    print(f"valor_mercado: {faltan} valores imputados con la media de su selección (en M€)")
    return jugadores


def imputar_calificacion(jugadores):
    """Imputación por regresión lineal, con un modelo para porteros y otro para el resto.

    Variables explicativas (las que indica el enunciado):
    - Porteros: paradas, goles concedidos y tarjetas. Los porteros casi no
      marcan ni asisten; su nota depende de lo que paran y encajan.
    - Jugadores de campo: goles, asistencias y tarjetas amarillas y rojas.
    Se entrena solo con jugadores que tienen nota real y han jugado, y la
    predicción se limita al rango 0-10 de la escala.
    """
    modelos = {
        "porteros": (jugadores["posicion"] == "GK",
                     ["paradas", "goles_concedidos", "tarjetas_amarillas", "tarjetas_rojas"]),
        "jugadores de campo": (jugadores["posicion"] != "GK",
                               ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas"]),
    }
    for nombre, (grupo, variables) in modelos.items():
        entrenamiento = jugadores[grupo & jugadores["calificacion_media"].notna()]
        faltan = grupo & jugadores["calificacion_media"].isna()

        modelo = LinearRegression().fit(entrenamiento[variables], entrenamiento["calificacion_media"])
        r2 = modelo.score(entrenamiento[variables], entrenamiento["calificacion_media"])
        prediccion = modelo.predict(jugadores.loc[faltan, variables]).clip(0, 10).round(2)
        jugadores.loc[faltan, "calificacion_media"] = prediccion
        print(f"calificacion_media ({nombre}): {faltan.sum()} valores imputados | "
              f"R² del modelo = {r2:.3f} | coeficientes = {dict(zip(variables, modelo.coef_.round(3)))}")

    assert jugadores["calificacion_media"].notna().all()
    assert jugadores["calificacion_media"].between(0, 10).all()
    return jugadores


def imputar_minutos(eventos):
    """Imputación por interpolación lineal con los eventos anteriores y posteriores del mismo partido.

    1. Un gol y su asistencia son la misma jugada (la asistencia va justo
       después del gol en el registro). Si solo uno de los dos tiene minuto,
       el otro toma el mismo.
    2. El resto de huecos se interpolan dentro de cada partido, siguiendo el
       orden del registro (index_evento). Si el hueco está al principio o al
       final del partido, se toma el minuto del evento más cercano.
    3. Se redondea a minutos enteros y se vuelve a igualar el minuto de cada
       asistencia al de su gol.
    """
    faltan = eventos["minuto_evento"].isna().sum()
    eventos = eventos.sort_index().copy()

    es_asistencia = eventos["tipo_evento"] == "Assist"
    id_gol = eventos.index[es_asistencia] - 1  # gol que origina cada asistencia
    minuto_gol = eventos.loc[id_gol, "minuto_evento"].to_numpy()
    minuto_asistencia = eventos.loc[es_asistencia, "minuto_evento"].to_numpy()
    eventos.loc[id_gol, "minuto_evento"] = pd.Series(minuto_gol).fillna(pd.Series(minuto_asistencia)).to_numpy()
    eventos.loc[es_asistencia, "minuto_evento"] = pd.Series(minuto_asistencia).fillna(pd.Series(minuto_gol)).to_numpy()

    eventos["minuto_evento"] = eventos.groupby("index_partido")["minuto_evento"].transform(
        lambda minutos: minutos.interpolate(method="linear").ffill().bfill())
    eventos["minuto_evento"] = eventos["minuto_evento"].round().astype(int)
    eventos.loc[es_asistencia, "minuto_evento"] = eventos.loc[id_gol, "minuto_evento"].to_numpy()

    assert eventos["minuto_evento"].notna().all()
    print(f"minuto_evento: {faltan} valores imputados por interpolación dentro de cada partido")
    return eventos


# =============================================================================
# 8) VALIDACIÓN Y EXPORTACIÓN
# =============================================================================

def validar(partidos, eventos, jugadores):
    """Comprueba que los DataFrames finales cumplen exactamente el enunciado."""
    assert partidos.index.name == "index_partido" and list(partidos.columns) == COLUMNAS_PARTIDOS
    assert eventos.index.name == "index_evento" and list(eventos.columns) == COLUMNAS_EVENTOS
    assert jugadores.index.name == "nombre_jugador" and list(jugadores.columns) == COLUMNAS_JUGADORES
    for nombre, df in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
        assert df.notna().all().all(), f"Quedan nulos en {nombre}"
        assert df.index.notna().all()
    assert partidos.index.is_unique and eventos.index.is_unique
    assert set(partidos["prorroga"]) <= {"SI", "NO"}
    assert eventos["index_partido"].isin(partidos.index).all()

    # Los goles registrados como eventos deben cuadrar con el marcador. Solo
    # queda un descuadre (partido 8, Australia): el registro original tiene un
    # gol menos que el marcador y no hay ningún dato con el que reconstruirlo,
    # así que el marcador de matches_mundial2026.csv se toma como fuente de verdad.
    goles = eventos[eventos["tipo_evento"] == "Goal"].groupby("index_partido").size()
    total = partidos["marcador_local"] + partidos["marcador_visitante"]
    descuadre = (total - goles.reindex(partidos.index, fill_value=0)) != 0
    print(f"\nPartidos cuyo número de goles en eventos no coincide con el marcador: "
          f"{descuadre.sum()} {list(partidos.index[descuadre])}")

    print("\n=== RESULTADO FINAL ===")
    for nombre, df in [("partidos", partidos), ("eventos", eventos), ("jugadores", jugadores)]:
        print(f"{nombre}: {df.shape[0]} filas x {df.shape[1]} columnas | índice '{df.index.name}' | nulos: {df.isna().sum().sum()}")


def exportar(partidos, eventos, jugadores):
    """Exporta los tres DataFrames a Excel con los nombres del enunciado.

    fecha_partido se guarda como fecha (no como texto) con el formato de celda
    dd/mmmm/aa del enunciado: Excel en español la muestra como 11/junio/26.
    """
    with pd.ExcelWriter(CARPETA / "partidosWC26.xlsx", engine="openpyxl") as escritor:
        partidos.to_excel(escritor)
        hoja = escritor.sheets["Sheet1"]
        columna_fecha = partidos.columns.get_loc("fecha_partido") + 2  # +1 índice, +1 base 1
        for (celda,) in hoja.iter_rows(min_row=2, min_col=columna_fecha, max_col=columna_fecha):
            celda.number_format = "dd/mmmm/yy"
    eventos.to_excel(CARPETA / "eventosWC26.xlsx")
    jugadores.to_excel(CARPETA / "jugadoresWC2026.xlsx")
    print("\nExportados: partidosWC26.xlsx, eventosWC26.xlsx y jugadoresWC2026.xlsx")


def main():
    # 1) Importación y exploración inicial de los 9 CSV
    datos = cargar_csv()
    for nombre, df in datos.items():
        exploracion_inicial(nombre, df)

    # 2-3) DataFrames con las columnas del enunciado
    partidos, eventos, jugadores = crear_dataframes(datos)

    # 4-5) Limpieza (partidos primero: eventos necesita la prórroga y los penaltis)
    partidos = limpiar_partidos(partidos)
    eventos = limpiar_eventos(eventos, partidos)
    jugadores = limpiar_jugadores(jugadores)

    # 6) Fechas con expresiones regulares
    partidos = reconstruir_fechas(partidos)

    # 7) Imputaciones
    print("\n--- Imputación de datos faltantes ---")
    jugadores = imputar_valor_mercado(jugadores)
    jugadores = imputar_calificacion(jugadores)
    eventos = imputar_minutos(eventos)

    # 8) Orden de columnas del enunciado, validación y exportación
    partidos = partidos[COLUMNAS_PARTIDOS]
    eventos = eventos[COLUMNAS_EVENTOS]
    jugadores = jugadores[COLUMNAS_JUGADORES]
    validar(partidos, eventos, jugadores)
    exportar(partidos, eventos, jugadores)


if __name__ == "__main__":
    main()
