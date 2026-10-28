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

pestana1, pestana2, pestana3 = st.tabs([
    "Ventanas de partidos",
    "Rendimiento de jugadores",
    "Impacto arbitral"
])

# 1. Eventos de un partido
with pestana1:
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


    # 2. Mapa de calor de eventos
    st.header("2. ¿En qué momentos ocurren más eventos?")

    # Selectores
    tipo_elegido = st.selectbox(
        "Tipo de evento para el mapa de calor",
        ["Todos", "Goal", "Assist", "Yellow Card", "Red Card", "VAR Review"]
    )

    ronda_elegida = st.selectbox(
        "Ronda para el mapa de calor",
        ["Todas"] + rondas
    )

    # Copiamos los datos para trabajar sin modificar el original
    datos_calor = eventos_partidos.copy()


    # Excluimos las tandas de penaltis: no forman parte del tiempo de juego
    datos_calor = datos_calor[
        datos_calor["tipo_evento"].isin([
            "Goal", "Assist", "Yellow Card", "Red Card", "VAR Review"
        ])
    ].copy()

    datos_calor = datos_calor[
        datos_calor["minuto_evento"].between(0, 120)
    ].copy()

    # Aplicamos los filtros
    if tipo_elegido != "Todos":
        datos_calor = datos_calor[
            datos_calor["tipo_evento"] == tipo_elegido
        ].copy()

    if ronda_elegida != "Todas":
        datos_calor = datos_calor[
            datos_calor["ronda"] == ronda_elegida
        ].copy()


    # Creamos intervalos de 15 minutos
    intervalos = [
        "0-15", "15-30", "30-45", "45-60",
        "60-75", "75-90", "90-105", "105-120"
    ]

    datos_calor["intervalo"] = ""

    for inicio in range(0, 120, 15):
        fin = inicio + 15

        if inicio == 0:
            mascara = datos_calor["minuto_evento"].between(0, fin)
        else:
            mascara = (
                (datos_calor["minuto_evento"] > inicio) &
                (datos_calor["minuto_evento"] <= fin)
            )

        datos_calor.loc[mascara, "intervalo"] = f"{inicio}-{fin}"

    # Contamos los eventos de cada tipo en cada intervalo
    resumen = datos_calor.groupby(
        ["tipo_evento", "intervalo"]
    ).size().reset_index(name="cantidad")

    # Organizamos los recuentos como una tabla
    tabla_calor = resumen.pivot(
        index="tipo_evento",
        columns="intervalo",
        values="cantidad"
    )

    # Ordenamos las columnas y completamos con cero los huecos
    tabla_calor = tabla_calor.reindex(columns=intervalos)
    tabla_calor = tabla_calor.fillna(0)

    if datos_calor.empty:
        st.write("No hay eventos para los filtros seleccionados.")

    else:
        figura = px.imshow(
            tabla_calor,
            text_auto=True,
            color_continuous_scale="Blues",
            aspect="auto",
            labels={
                "x": "Minuto del partido",
                "y": "Tipo de evento",
                "color": "Número de eventos"
            },
            title="Distribución de eventos durante el partido"
        )

        st.plotly_chart(figura)


    # 3. Gráfico circular de eventos a favor y en contra

    st.header("3. Eventos a favor y en contra")

    seleccion_elegida = st.selectbox(
        "Selección para analizar sus eventos",
        selecciones
    )

    # Seleccionamos todos los eventos de los partidos de esa selección
    datos_seleccion = eventos_partidos[
        (eventos_partidos["seleccion_local"] == seleccion_elegida) |
        (eventos_partidos["seleccion_visitante"] == seleccion_elegida)
    ].copy()


    # Clasificación cuando el evento pertenece a nuestra selección
    categorias_propias = {
        "Goal": "Gol a favor",
        "Assist": "Asistencia a favor",
        "Yellow Card": "Amarilla propia (en contra)",
        "Red Card": "Roja propia (en contra)",
        "Penalty Shootout Goal": "Gol de tanda a favor",
        "Penalty Shootout Miss": "Fallo propio en tanda (en contra)",
        "VAR Review": "Revisión VAR (neutral)"
    }

    # Clasificación cuando el evento pertenece al rival
    categorias_rival = {
        "Goal": "Gol en contra",
        "Assist": "Asistencia del rival (en contra)",
        "Yellow Card": "Amarilla al rival (a favor)",
        "Red Card": "Roja al rival (a favor)",
        "Penalty Shootout Goal": "Gol de tanda en contra",
        "Penalty Shootout Miss": "Fallo rival en tanda (a favor)",
        "VAR Review": "Revisión VAR (neutral)"
    }

    # Identificamos quién es el rival en cada fila
    datos_seleccion["rival"] = datos_seleccion["seleccion_local"]

    mascara_local = (
        datos_seleccion["seleccion_local"] == seleccion_elegida
    )

    datos_seleccion.loc[mascara_local, "rival"] = (
        datos_seleccion.loc[mascara_local, "seleccion_visitante"]
    )

    # Identificamos los eventos propios y los del rival
    mascara_propia = (
        datos_seleccion["seleccion_evento"] == seleccion_elegida
    )

    mascara_rival = (
        datos_seleccion["seleccion_evento"] == datos_seleccion["rival"]
    )

    datos_seleccion["categoria"] = "Sin clasificar"

    datos_seleccion.loc[mascara_propia, "categoria"] = (
        datos_seleccion.loc[mascara_propia, "tipo_evento"]
        .map(categorias_propias)
    )

    datos_seleccion.loc[mascara_rival, "categoria"] = (
        datos_seleccion.loc[mascara_rival, "tipo_evento"]
        .map(categorias_rival)
    )

    # El VAR es neutral, independientemente de la selección asociada
    datos_seleccion.loc[
        datos_seleccion["tipo_evento"] == "VAR Review",
        "categoria"
    ] = "Revisión VAR (neutral)"

    datos_seleccion["categoria"] = (
        datos_seleccion["categoria"].fillna("Sin clasificar")
    )

    # Contamos los eventos de cada categoría
    resumen = (
        datos_seleccion.groupby("categoria")
        .size()
        .reset_index(name="cantidad")
    )

    resumen = resumen.sort_values("cantidad", ascending=False)

    if datos_seleccion.empty:
        st.write("No hay eventos para esta selección.")

    else:
        figura = px.pie(
            resumen,
            names="categoria",
            values="cantidad",
            hole=0.4,
            title=f"Eventos en los partidos de {seleccion_elegida}"
        )

        # Mostramos la cantidad y el porcentaje en cada sector
        figura.update_traces(textinfo="value+percent")

        st.plotly_chart(figura)

        st.write("Detalle de los eventos:")
        st.write(resumen)


# Análisis 2 - Rendimiento de jugadores clave
with pestana2:
    # Gráfico de dispersión "Valor mercado" vs "Calificación media"
    st.header("4. Valor Mercado vs Calificación Media")

    # Filtramos el dataset para coger jugadores con min 180 minutos y valor mercado y calificación media
    datos_jug = jugadores[jugadores["minutos_jugados"] >= 180].copy()
    datos_jug = datos_jug.dropna(subset=["valor_mercado", "calificacion_media"])

    # Selector: por qué variable filtrar
    criterio = st.selectbox("Filtrar por", ["Sin filtro", "Selección", "Partidos jugados", "Posición"])

    # Creamos un selector para ver si hacemos alguno de los tres filtros requeridos
    criterio = st.selectbox("Filtrar por", ["Sin filtro", "Selección", "Partidos jugados", "Posición"])

    if criterio == "Selección":
        seleleccion = st.selectbox("Selección", sorted(datos_jug["seleccion_nacional"].unique()))
        datos_jug = datos_jug[datos_jug["seleccion_nacional"] == seleleccion]

    elif criterio == "Partidos jugados":
        partdos_minimos, partdos_maximos = int(datos_jug["partidos_jugados"].min()), int(datos_jug["partidos_jugados"].max())
        if partdos_minimos < partdos_maximos:
            rango = st.slider("Partidos jugados", partdos_minimos, partdos_maximos, (partdos_minimos, partdos_maximos))
            datos_jug = datos_jug[datos_jug["partidos_jugados"].between(*rango)]

    elif criterio == "Posición":
        pos = st.selectbox("Posición", sorted(datos_jug["posicion"].unique()))
        datos_jug = datos_jug[datos_jug["posicion"] == pos]

    if len(datos_jug) < 2:
        st.write("No hay suficientes jugadores para los filtros seleccionados.")
    else:
        fig = px.scatter(
            datos_jug,
            x="valor_mercado",
            y="calificacion_media",
            color="posicion",
            hover_data=["nombre_jugador", "seleccion_nacional", "partidos_jugados", "minutos_jugados"],
            title="Valor de mercado vs. calificación media",
            labels={"valor_mercado": "Valor de mercado (€)",
                    "calificacion_media": "Calificación media"},
        )
        fig.update_xaxes(type="log")
        st.plotly_chart(fig)

        correlacion = datos_jug["valor_mercado"].corr(datos_jug["calificacion_media"])
        st.write(f"Correlación (Pearson): {correlacion:.2f}")


    # Punto 5
    # Contamos los eventos de cada jugador (a partir de eventos)
    metricas = jugadores.copy()
    metricas = metricas[metricas["minutos_jugados"] >= 180].copy()

    metricas["goles"] = metricas["nombre_jugador"].map(eventos[eventos["tipo_evento"] == "Goal"].groupby("nombre_jugador").size()).fillna(0)
    metricas["asistencias"] = metricas["nombre_jugador"].map(eventos[eventos["tipo_evento"] == "Assist"].groupby("nombre_jugador").size()).fillna(0)
    metricas["amarillas"] = metricas["nombre_jugador"].map(eventos[eventos["tipo_evento"] == "Yellow Card"].groupby("nombre_jugador").size()).fillna(0)
    metricas["rojas"] = metricas["nombre_jugador"].map(eventos[eventos["tipo_evento"] == "Red Card"].groupby("nombre_jugador").size()).fillna(0)

    # Goles concedidos: solo tiene sentido para porteros (goles recibidos por su selección)
    goles_por_seleccion = (eventos_partidos[eventos_partidos["tipo_evento"] == "Goal"]
                        .groupby("seleccion_evento").size())

    def goles_recibidos(sel):
        # goles marcados por los rivales en partidos de esa selección
        partidos_sel = eventos_partidos[(eventos_partidos["seleccion_local"] == sel) |(eventos_partidos["seleccion_visitante"] == sel)]
        goles = partidos_sel[partidos_sel["tipo_evento"] == "Goal"]
        return (goles["seleccion_evento"] != sel).sum()

    es_portero = metricas["posicion"].str.contains("Goalkeeper|Portero", case=False, na=False)
    metricas["goles_concedidos"] = 0
    metricas.loc[es_portero, "goles_concedidos"] = (metricas.loc[es_portero, "seleccion_nacional"].map(goles_recibidos))

    # Métricas por minuto
    m = metricas["minutos_jugados"]
    metricas["goles_min"] = metricas["goles"] / m
    metricas["asist_min"] = metricas["asistencias"] / m
    metricas["ga_min"] = (metricas["goles"] + metricas["asistencias"]) / m
    metricas["concedidos_min"] = metricas["goles_concedidos"] / m
    metricas["amarillas_min"] = metricas["amarillas"] / m
    metricas["rojas_min"] = metricas["rojas"] / m

    # Métrica agregada: normalizamos todo entre 0 y 1 y ponderamos
    cols = ["goles_min", "asist_min", "ga_min", "concedidos_min", "amarillas_min", "rojas_min"]
    norm = (metricas[cols] - metricas[cols].min()) / (metricas[cols].max() - metricas[cols].min())
    norm = norm.fillna(0)

    metricas["metrica_agregada"] = (
        0.35 * norm["goles_min"]
        + 0.25 * norm["asist_min"]
        + 0.15 * norm["ga_min"]
        - 0.10 * norm["concedidos_min"]
        - 0.10 * norm["amarillas_min"]
        - 0.05 * norm["rojas_min"]
    )

    # Ranking de valor de mercado entre TODOS los jugadores (1º = más valioso)
    jugadores["ranking_valor"] = jugadores["valor_mercado"].rank(ascending=False, method="min").astype(int)
    metricas["ranking_valor"] = metricas["nombre_jugador"].map(
        jugadores.set_index("nombre_jugador")["ranking_valor"]
    )


# Analisis 3 - Impacto arbitral

with pestana3:
    # 7. Tarjetas por partido y ronda
    st.header("7. Distribución de tarjetas por ronda")

    # Seleccionamos únicamente los eventos de tarjetas
    tarjetas = eventos[
        eventos["tipo_evento"].isin(["Yellow Card", "Red Card"])
    ].copy()

    # Contamos cuántas tarjetas hay en cada partido
    tarjetas_por_partido = tarjetas.groupby("index_partido").size()

    # Partimos de todos los partidos para incluir los que no tienen tarjetas
    datos_tarjetas = partidos.copy()

    datos_tarjetas["numero_tarjetas"] = (
        datos_tarjetas["index_partido"].map(tarjetas_por_partido)
    )

    # Si un partido no aparece en el recuento, tuvo cero tarjetas registradas
    datos_tarjetas["numero_tarjetas"] = (
        datos_tarjetas["numero_tarjetas"].fillna(0).astype(int)
    )

    # Orden de las rondas
    orden_rondas = [
        "Group Stage",
        "Round of 32",
        "Round of 16",
        "Quarter-finals",
        "Semi-finals",
        "Third-place match",
        "Final"
    ]

    # Creamos el diagrama de caja
    figura = px.box(
        datos_tarjetas,
        x="ronda",
        y="numero_tarjetas",
        color="ronda",
        points="all",
        hover_data=["partido", "arbitro_partido"],
        category_orders={"ronda": orden_rondas},
        labels={
            "ronda": "Ronda del Mundial",
            "numero_tarjetas": "Número de tarjetas",
            "partido": "Partido",
            "arbitro_partido": "Árbitro"
        },
        title="Tarjetas por partido a lo largo del Mundial"
    )

    # Ocultamos la leyenda porque las rondas ya aparecen en el eje X
    figura.update_layout(showlegend=False)

    st.plotly_chart(figura)

    # Resumen numérico para apoyar las conclusiones
    resumen_tarjetas = (
        datos_tarjetas.groupby("ronda")["numero_tarjetas"]
        .agg(["count", "mean", "median"])
    )

    resumen_tarjetas = resumen_tarjetas.reindex(orden_rondas)

    resumen_tarjetas = resumen_tarjetas.rename(columns={
        "count": "Partidos",
        "mean": "Media de tarjetas",
        "median": "Mediana de tarjetas"
    })

    st.write("Resumen por ronda:")
    st.write(resumen_tarjetas.round(2))