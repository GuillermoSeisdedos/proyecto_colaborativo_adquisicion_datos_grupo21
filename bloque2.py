import pandas as pd
import plotly.express as px
import streamlit as st

# Cargamos los resultados del bloque 1
partidos = pd.read_excel("partidosWC26.xlsx")
eventos = pd.read_excel("eventosWC26.xlsx")
jugadores = pd.read_excel("jugadoresWC2026.xlsx")

# Unificamos los dos nombres que aparecen para el mismo evento
eventos["tipo_evento"] = eventos["tipo_evento"].replace({"Review VAR": "VAR Review"})

# Eliminamos espacios sobrantes en los nombres de las rondas
partidos["ronda"] = partidos["ronda"].str.strip()

# Creamos un nombre para identificar cada partido
partidos["partido"] = (partidos["seleccion_local"] + " - " + partidos["seleccion_visitante"] + " (" + partidos["index_partido"].astype(str) + ")")

# Añadimos a cada evento la información de su partido
eventos_partidos = eventos.merge(partidos[["index_partido", "partido", "ronda","seleccion_local", "seleccion_visitante", "arbitro_partido"]], on="index_partido", how="left")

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

# 1. Eventos de un partido

st.header("1. Eventos de un partido")

partido_elegido = st.selectbox(
    "Escoge un partido",
    partidos["partido"].tolist()
)

eventos_partido = eventos_partidos[
    eventos_partidos["partido"] == partido_elegido
].copy()

# Obtenemos las selecciones del partido
datos_partido = partidos[
    partidos["partido"] == partido_elegido
]

local = datos_partido["seleccion_local"].iloc[0]
visitante = datos_partido["seleccion_visitante"].iloc[0]

# Local hacia arriba y visitante hacia abajo
eventos_partido["altura"] = eventos_partido["seleccion_evento"].map({
    local: 1,
    visitante: -1
})

colores = {
    "Goal": "green",
    "Assist": "blue",
    "Yellow Card": "yellow",
    "Red Card": "red",
    "VAR Review": "pink",
    "Penalty Shootout Goal": "purple",
    "Penalty Shootout Miss": "orange"
}

figura = px.bar(
    eventos_partido,
    x="minuto_evento",
    y="altura",
    color="tipo_evento",
    color_discrete_map=colores,
    barmode="relative",
    hover_data=[
        "nombre_jugador",
        "minuto_evento",
        "seleccion_evento"
    ],
    title=partido_elegido,
    labels={
        "minuto_evento": "Minuto",
        "altura": f"← {visitante} | {local} →",
        "tipo_evento": "Tipo de evento"
    }
)

# Barras estrechas para señalar cada evento
figura.update_traces(width=0.8)

# Ocultamos los números del eje vertical
figura.update_yaxes(
    showticklabels=False,
    title_text=f"↓ {visitante} | {local} ↑"
)

# Señalamos el descanso y el minuto 90
figura.add_vline(
    x=45,
    line_dash="dash",
    annotation_text="Descanso"
)

figura.add_vline(
    x=90,
    line_dash="dash",
    annotation_text="90'"
)

st.plotly_chart(figura)