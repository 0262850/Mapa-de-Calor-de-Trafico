import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import time

st.title("MAPA DE CALOR DE TRÁFICO")
st.write("Sergio Dávila Trejo")

# --- Cargar datos ---
df = pd.read_csv("dataset2024 (1).csv", encoding="UTF-8")
df["Coordx"] = pd.to_numeric(df["Coordx"], errors="coerce")
df["Coordy"] = pd.to_numeric(df["Coordy"], errors="coerce")
df = df.dropna(subset=["Coordx", "Coordy"])

# Convertir timestamp ISO8601
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

# Ordenar por tiempo
df = df.sort_values("timestamp")

# --- Calcular intervalo adaptativo ---
total_seconds = (df["timestamp"].max() - df["timestamp"].min()).total_seconds()

if total_seconds > 6 * 3600:          # más de 6 horas
    interval = "5min"
elif total_seconds > 3600:           # 1–6 horas
    interval = "1min"
elif total_seconds > 600:            # 10–60 min
    interval = "10s"
else:                                # menos de 10 min
    interval = "5s"

st.sidebar.write(f"⏱ Intervalo automático: **{interval}**")

# Resample adaptivo
df = df.set_index("timestamp")

groups = list(df.resample(interval))

# Centro del mapa
center_lat = df["Coordy"].mean()
center_lon = df["Coordx"].mean()

map_placeholder = st.empty()

# --- Animación dinámica ---
for (time_value, batch) in groups:

    if len(batch) == 0:
        continue

    # HEATMAP AGREGADO -------------------------
    nx, ny = 80, 80  # tamaño equilibrado
    xmin, xmax = batch["Coordx"].min(), batch["Coordx"].max()
    ymin, ymax = batch["Coordy"].min(), batch["Coordy"].max()

    # evitar rango cero
    if xmin == xmax:
        xmin -= 0.0001; xmax += 0.0001
    if ymin == ymax:
        ymin -= 0.0001; ymax += 0.0001

    H, xedges, yedges = np.histogram2d(
        batch["Coordx"], batch["Coordy"], bins=[nx, ny],
        range=[[xmin, xmax], [ymin, ymax]]
    )

    cx = (xedges[:-1] + xedges[1:]) / 2
    cy = (yedges[:-1] + yedges[1:]) / 2

    ix, iy = np.where(H > 0)

    heat_rows = []
    for i, j in zip(ix, iy):
        heat_rows.append({
            "Coordx": float(cx[i]),
            "Coordy": float(cy[j]),
            "weight": float(H[i, j])
        })

    agg_df = pd.DataFrame(heat_rows)

    # HEATMAP LAYER
    heatmap_layer = pdk.Layer(
        "HeatmapLayer",
        data=agg_df,
        get_position=["Coordx", "Coordy"],
        get_weight="weight",
        radiusPixels=60,
        intensity=1,
        threshold=0.03,
    )

    # SCATTERPOINT LAYER (puntos reales)
    scatter_layer = pdk.Layer(
        "ScatterplotLayer",
        data=batch.sample(min(3000, len(batch))),
        get_position=["Coordx", "Coordy"],
        get_radius=30,
        get_fill_color=[255, 0, 0],
        pickable=True,
    )

    view_state = pdk.ViewState(
        latitude=center_lat,
        longitude=center_lon,
        zoom=11,
        pitch=0,
    )

    map_placeholder.pydeck_chart(
        pdk.Deck(layers=[heatmap_layer, scatter_layer],
                 initial_view_state=view_state)
    )

    time.sleep(0.4)  # velocidad de animación


