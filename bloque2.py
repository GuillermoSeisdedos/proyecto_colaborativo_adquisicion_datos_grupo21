import pandas as pd
import plotly.express as px
import streamlit as st

# Cargamos los resultados del bloque 1
partidos = pd.read_excel("partidosWC26.xlsx")
eventos = pd.read_excel("eventosWC26.xlsx")
jugadores = pd.read_excel("jugadoresWC2026.xlsx")

# Unificamos los dos nombres que aparecen para el mismo evento
eventos["tipo_evento"] = eventos["tipo_evento"].replace({
    "Review VAR": "VAR Review"
})

# Eliminamos espacios sobrantes en los nombres de las rondas
partidos["ronda"] = partidos["ronda"].str.strip()

# Creamos un nombre para identificar cada partido
partidos["partido"] = (
    partidos["seleccion_local"] + " - " +
    partidos["seleccion_visitante"] + " (" +
    partidos["index_partido"].astype(str) + ")"
)

# Añadimos a cada evento la información de su partido
eventos_partidos = eventos.merge(
    partidos[[
        "index_partido", "partido", "ronda",
        "seleccion_local", "seleccion_visitante",
        "arbitro_partido"
    ]],
    on="index_partido",
    how="left"
)

# Opciones que reutilizaremos en los selectores
selecciones = jugadores["seleccion_nacional"].drop_duplicates().tolist()
posiciones = jugadores["posicion"].drop_duplicates().tolist()

rondas = [
    "Group Stage",
    "Round of 32",
    "Round of 16",
    "Quarter-finals",
    "Semi-finals",
    "Third-place match",
    "Final"
]

st.title("Análisis del Mundial 2026")