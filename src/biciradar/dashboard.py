"""BiciRadar Bogotá: station picker, live counts and historical availability."""
import os
from math import radians, sin, cos, sqrt, atan2
import pandas as pd
import streamlit as st
from biciradar.gbfs import fetch, available
from biciradar.database import connection

st.set_page_config(page_title="BiciRadar Bogotá", page_icon="🚲", layout="wide")
st.title("BiciRadar Bogotá")
st.caption("Disponibilidad actual de bicicletas de Tembici por estación")

@st.cache_data(ttl=60, show_spinner=False)
def live():
    info, status, meta = fetch()
    mapping = {str(s["station_id"]): s for s in info}
    rows = []
    for s in status:
        i = mapping.get(str(s.get("station_id")))
        if i:
            rows.append({"id": str(s["station_id"]), "name": str(i.get("name") or s["station_id"]),
                "lat": i.get("lat"), "lon": i.get("lon"), "bikes": available(s),
                "docks": s.get("num_docks_available"), "renting": bool(s.get("is_renting", True))})
    return pd.DataFrame(rows), meta

try:
    df, meta = live()
except Exception as exc:
    st.error("No se pudo consultar el feed de Tembici.")
    st.code(str(exc))
    st.stop()

if df.empty:
    st.warning("No encontramos estaciones.")
    st.stop()

df = df.sort_values("name")
selected = st.selectbox("Escoge tu estación", df["id"].tolist(),
    format_func=lambda sid: df.loc[df.id == sid, "name"].iloc[0],
    index=next((idx for idx,s in enumerate(df.name) if "palatino" in s.lower()), 0))
station = df.loc[df.id == selected].iloc[0]
a,b,c = st.columns(3)
a.metric("Bicicletas ahora", int(station.bikes))
b.metric("Espacios libres", "—" if pd.isna(station.docks) else int(station.docks))
c.metric("Operativa", "Sí" if station.renting else "No")
st.caption(f"Última actualización anunciada por el feed: {meta.get('last_updated', 'desconocida')}")

st.subheader("Bicis cerca de esta estación")
def dist(lat, lon):
    dlat = radians(float(lat)-float(station.lat))
    dlon = radians(float(lon)-float(station.lon))
    x = sin(dlat/2)**2 + cos(radians(float(station.lat)))*cos(radians(float(lat)))*sin(dlon/2)**2
    return 2*6371*atan2(sqrt(x),sqrt(1-x))

if pd.notna(station.lat) and pd.notna(station.lon):
    nearby = df.dropna(subset=["lat","lon"]).copy()
    nearby["km"] = nearby.apply(lambda s: dist(s.lat,s.lon), axis=1)
    nearby = nearby[nearby.id != selected].nsmallest(10,"km")
    plotted = pd.concat([df[df.id == selected], nearby])
    st.map(plotted, latitude="lat", longitude="lon")
    st.dataframe(nearby[["name","bikes","docks","km"]].rename(
        columns={"name":"Estación","bikes":"Bicicletas","docks":"Espacios","km":"Distancia en línea recta (km)"}),hide_index=True)

st.subheader("Fluctuación histórica")
if not os.getenv("DATABASE_URL"):
    st.info("La serie histórica aparecerá después de conectar PostgreSQL y activar el recolector.")
else:
    try:
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT observed_at,bikes_available FROM snapshots WHERE station_id=%s ORDER BY observed_at", (selected,))
                hist = pd.DataFrame(cur.fetchall(), columns=["observed_at","bikes_available"])
        if hist.empty:
            st.info("Todavía no hay snapshots de esta estación.")
        else:
            hist["observed_at"] = pd.to_datetime(hist["observed_at"], utc=True).dt.tz_convert("America/Bogota")
            st.line_chart(hist.set_index("observed_at")["bikes_available"])
            hist["weekday"] = hist["observed_at"].dt.day_name()
            hist["hour"] = hist["observed_at"].dt.hour
            summary = hist.groupby(["weekday","hour"]).agg(n=("bikes_available","size"),
                availability=("bikes_available",lambda x:(x>0).mean())).reset_index()
            summary = summary[summary.n>=5]
            st.subheader("Frecuencia observada con al menos una bicicleta")
            if summary.empty:
                st.info("Faltan observaciones por día y hora.")
            else:
                st.dataframe(summary,hide_index=True)
                st.caption("Frecuencia descriptiva por observación, NO predicción calibrada de llegada.")
    except Exception as exc:
        st.warning(f"Sin histórico disponible: {exc}")

st.caption("Los datos GBFS no permiten rastrear bicicletas en viajes activos ni reconstruir viajes individuales.")
