# app.py
import streamlit as st
import pandas as pd
import numpy as np
import datetime as dt
import plotly.express as px
import folium
from streamlit_folium import st_folium

st.set_page_config(layout='wide', page_title='DWLR Groundwater Dashboard')

# -------------------- Helpers --------------------
@st.cache_data
def load_sample_data(path='sample_dwlr.csv'):
    # Expected columns: station_id, lat, lon, timestamp, water_level_m
    df = pd.read_csv(path, parse_dates=['timestamp'])
    return df

@st.cache_data
def preprocess(df, resample_rule='1D'):
    # Resample each station to daily and forward-fill small gaps
    out = []
    for sid, g in df.groupby('station_id'):
        g = g.set_index('timestamp').sort_index()
        g = g[['water_level_m']]
        g = g.resample(resample_rule).mean()
        g['water_level_m'] = g['water_level_m'].interpolate(limit=3)
        g['station_id'] = sid
        out.append(g.reset_index())
    return pd.concat(out, ignore_index=True)

# Simple recharge estimator
def estimate_recharge(df, sy=0.02, window_days=1):
    df = df.sort_values(['station_id','timestamp'])
    df['prev_level'] = df.groupby('station_id')['water_level_m'].shift(window_days)
    df['dh_m'] = df['water_level_m'] - df['prev_level']
    df['recharge_mm'] = df['dh_m'].clip(lower=0) * sy * 1000
    return df

# -------------------- App UI --------------------
st.title('DWLR Groundwater — Prototype Dashboard')

st.sidebar.header('Configuration')
uploaded = st.sidebar.file_uploader('Upload DWLR CSV', type=['csv'])
resample_rule = st.sidebar.selectbox('Resample', ['1D','12H','6H'])
sy = st.sidebar.number_input('Specific yield (Sy)', value=0.02, min_value=0.001, max_value=0.5, step=0.005)

if uploaded is not None:
    df_raw = pd.read_csv(uploaded, parse_dates=['timestamp'])
else:
    st.sidebar.info('Using sample dataset')
    df_raw = load_sample_data()

if df_raw is None or df_raw.empty:
    st.error('No data available. Upload a CSV with columns: station_id, lat, lon, timestamp, water_level_m')
    st.stop()

# ensure required columns exist
required = {'station_id','timestamp','water_level_m'}
if not required.issubset(set(df_raw.columns)):
    st.error(f'Missing required columns. Required: {required}. Your columns: {list(df_raw.columns)}')
    st.stop()

df = preprocess(df_raw, resample_rule)
df = estimate_recharge(df, sy=sy, window_days=1)

# Map view
st.subheader('Station map (latest reading)')
latest = df.sort_values('timestamp').groupby('station_id').last().reset_index()

# fallback location
if 'lat' in latest.columns and 'lon' in latest.columns and not latest[['lat','lon']].dropna().empty:
    center = [latest['lat'].mean(), latest['lon'].mean()]
else:
    center = [20.5937,78.9629]  # center of India fallback

m = folium.Map(location=center, zoom_start=6)
for _, r in latest.iterrows():
    lat = r.get('lat', None)
    lon = r.get('lon', None)
    if pd.isna(lat) or pd.isna(lon):
        continue
    lvl = r.get('water_level_m', None)
    color = 'green' if r.get('recharge_mm',0)>0 else 'red'
    folium.CircleMarker(location=[lat, lon], radius=6, color=color, fill=True,
                        popup=f\"Station {r['station_id']}\\nwl={r.get('water_level_m'):.2f} m\\nrecharge={r.get('recharge_mm'):.2f} mm\").add_to(m)

st_folium(m, width=900, height=450)

# Station selector and timeseries
st.subheader('Station detail')
sid = st.selectbox('Select station', latest['station_id'].unique())
period = st.selectbox('Period', ['7D','30D','90D','365D'])

end = df['timestamp'].max()
# parse period
days = int(period.replace('D',''))
start = end - pd.Timedelta(days=days)

sdf = df[(df['station_id']==sid) & (df['timestamp']>=start)]
if sdf.empty:
    st.warning('No data for this station in the selected period')
else:
    fig = px.line(sdf, x='timestamp', y='water_level_m', title=f'Water level — {sid}')
    fig2 = px.bar(sdf, x='timestamp', y='recharge_mm', title='Estimated recharge (mm)')
    st.plotly_chart(fig, use_container_width=True)
    st.plotly_chart(fig2, use_container_width=True)

# Export
st.sidebar.header('Export')
if st.sidebar.button('Prepare station CSV'):
    tmp = sdf.to_csv(index=False)
    st.sidebar.download_button('Download station CSV', data=tmp, file_name=f'{sid}_report.csv')

st.sidebar.markdown('**Notes**: Prototype. For production: use TimescaleDB, secure API, and tune Sy per aquifer.')
