from bloque1 import *


if __name__ == "__main__":
    for df_nombre in df_creados.keys():
        print(f"Exploración inicial de {df_nombre}")
        exp_ini(df_creados[df_nombre])
    partidos, jugadores, eventos = punto_3_crear()
    exp_ini(partidos)
    exp_ini(eventos)
    exp_ini(jugadores)
    partidos, jugadores, eventos = punto_4_5_6_7_limpiar(partidos, jugadores, eventos)
    partidos.to_excel("partidosWC26.xlsx")
    eventos.to_excel("eventosWC26.xlsx")
    jugadores.to_excel("jugadoresWC2026.xlsx")
   