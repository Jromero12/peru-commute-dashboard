from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==============================
# Configuracion
# ==============================
PROJECT_ROOT = Path(__file__).resolve().parent
ASSETS_DIR = PROJECT_ROOT / "assets"
CUBE_PATH = PROJECT_ROOT / "data" / "processed" / "commute_cube_person.csv"
TABLE1_PATH = PROJECT_ROOT / "outputs" / "tables" / "table1_replicated.csv"
DICT_PATH = PROJECT_ROOT / "outputs" / "tables" / "commute_cube_data_dictionary.csv"

REPO_URL = "https://github.com/Jromero12/peru-commute-dashboard"
PAPER_URL = "https://www.bcrp.gob.pe/docs/Publicaciones/Documentos-de-Trabajo/2025/documento-de-trabajo-009-2025.pdf"

AZUL_2010 = "#0A2540"
MORADO_2024 = "#7B61FF"
AZUL_MEDIO = "#1F3A5F"
AZUL_ELECTRICO = "#2D9CDB"
BLANCO = "#FFFFFF"
GRIS_CLARO = "#E5E7EB"
GRIS_SUAVE = "#6B7280"
GRIS_LINEA = "#D1D5DB"
TEXTO_OSCURO = "#111827"

DEPARTMENT_COORDS = {
    "AMAZONAS": (-6.2317, -77.8690),
    "ANCASH": (-9.5278, -77.5278),
    "APURIMAC": (-13.6372, -72.8781),
    "AREQUIPA": (-16.3989, -71.5350),
    "AYACUCHO": (-13.1631, -74.2240),
    "CAJAMARCA": (-7.1617, -78.5128),
    "CALLAO": (-12.0600, -77.1400),
    "CUSCO": (-13.5319, -71.9675),
    "HUANCAVELICA": (-12.7826, -74.9727),
    "HUANUCO": (-9.9306, -76.2422),
    "ICA": (-14.0678, -75.7286),
    "JUNIN": (-12.0651, -75.2049),
    "LA LIBERTAD": (-8.1091, -79.0215),
    "LAMBAYEQUE": (-6.7714, -79.8409),
    "LIMA": (-12.0464, -77.0428),
    "LORETO": (-3.7437, -73.2516),
    "MADRE DE DIOS": (-12.5933, -69.1891),
    "MOQUEGUA": (-17.1940, -70.9357),
    "PASCO": (-10.6864, -76.2622),
    "PIURA": (-5.1945, -80.6328),
    "PUNO": (-15.8402, -70.0219),
    "SAN MARTIN": (-6.0349, -76.9717),
    "TACNA": (-18.0146, -70.2536),
    "TUMBES": (-3.5669, -80.4515),
    "UCAYALI": (-8.3791, -74.5539),
}

LIMA_DISTRICT_COORDS = {
    "ANCON": (-11.773, -77.178),
    "ATE": (-12.043, -76.944),
    "BARRANCO": (-12.149, -77.021),
    "BELLAVISTA": (-12.061, -77.129),
    "BREÑA": (-12.058, -77.050),
    "CALLAO": (-12.063, -77.147),
    "CARABAYLLO": (-11.892, -77.041),
    "CARMEN DE LA LEGUA REYNOSO": (-12.044, -77.098),
    "CHORRILLOS": (-12.172, -77.025),
    "CIENEGUILLA": (-12.102, -76.816),
    "COMAS": (-11.933, -77.050),
    "EL AGUSTINO": (-12.044, -76.995),
    "INDEPENDENCIA": (-11.992, -77.050),
    "LA MOLINA": (-12.079, -76.948),
    "LA PERLA": (-12.072, -77.121),
    "LA VICTORIA": (-12.071, -77.015),
    "LINCE": (-12.084, -77.034),
    "LOS OLIVOS": (-11.991, -77.074),
    "LURIGANCHO": (-11.939, -76.707),
    "LURIN": (-12.273, -76.872),
    "MAGDALENA DEL MAR": (-12.092, -77.072),
    "MAGDALENA VIEJA": (-12.077, -77.090),
    "MIRAFLORES": (-12.121, -77.030),
    "MI PERU": (-11.856, -77.126),
    "PACHACAMAC": (-12.229, -76.857),
    "PUCUSANA": (-12.483, -76.797),
    "PUENTE PIEDRA": (-11.865, -77.076),
    "RIMAC": (-12.028, -77.041),
    "SAN BORJA": (-12.108, -76.995),
    "SAN ISIDRO": (-12.099, -77.036),
    "SAN JUAN DE LURIGANCHO": (-12.000, -76.998),
    "SAN JUAN DE MIRAFLORES": (-12.157, -76.972),
    "SAN MARTIN DE PORRES": (-12.001, -77.084),
    "SAN MIGUEL": (-12.078, -77.095),
    "SANTA ANITA": (-12.044, -76.972),
    "SANTA ROSA": (-11.793, -77.171),
    "SANTIAGO DE SURCO": (-12.139, -76.992),
    "SURQUILLO": (-12.117, -77.020),
    "VENTANILLA": (-11.876, -77.127),
    "VILLA EL SALVADOR": (-12.220, -76.945),
    "VILLA MARIA DEL TRIUNFO": (-12.162, -76.943),
    "LIMA": (-12.046, -77.043),
}

st.set_page_config(page_title="Tiempo de traslado al trabajo en Perú", layout="wide")

# ==============================
# Estilos
# ==============================
st.markdown(
    f"""
    <style>
        .stApp {{
            background-color: {BLANCO};
            color: {TEXTO_OSCURO};
        }}
        .main .block-container {{
            max-width: 1400px;
            padding-top: 1.4rem;
            padding-bottom: 3.5rem;
        }}
        h1, h2, h3 {{
            color: {AZUL_2010};
            letter-spacing: -0.02em;
        }}
        .hero-title {{
            font-size: 3.6rem;
            line-height: 0.98;
            font-weight: 800;
            color: {AZUL_2010};
            margin-bottom: 0.8rem;
            max-width: 920px;
        }}
        .hero-subtitle {{
            font-size: 1.18rem;
            line-height: 1.75;
            color: {GRIS_SUAVE};
            max-width: 820px;
            margin-bottom: 1.15rem;
        }}
        .hero-quote {{
            border-left: 3px solid {MORADO_2024};
            padding-left: 1rem;
            color: {TEXTO_OSCURO};
            font-size: 1.06rem;
            max-width: 820px;
            margin-top: 1.15rem;
            margin-bottom: 0.35rem;
        }}
        .hero-kicker {{
            color: {MORADO_2024};
            font-size: 0.82rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.65rem;
        }}
        .hero-wrap {{
            padding-top: 0.8rem;
            padding-bottom: 0.8rem;
        }}
        .section-kicker {{
            color: {MORADO_2024};
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.35rem;
        }}
        .section-title {{
            font-size: 1.95rem;
            line-height: 1.15;
            font-weight: 700;
            color: {AZUL_2010};
            margin-bottom: 0.45rem;
            max-width: 760px;
        }}
        .section-copy {{
            color: {GRIS_SUAVE};
            font-size: 1rem;
            line-height: 1.7;
            max-width: 760px;
            margin-bottom: 1.3rem;
        }}
        .metric-card {{
            background: {BLANCO};
            border: 1px solid {GRIS_CLARO};
            border-radius: 16px;
            padding: 1rem 1rem 0.85rem 1rem;
            min-height: 120px;
        }}
        .metric-label {{
            color: {GRIS_SUAVE};
            font-size: 0.84rem;
            margin-bottom: 0.5rem;
        }}
        .metric-value {{
            color: {AZUL_2010};
            font-size: 1.8rem;
            font-weight: 700;
            line-height: 1.05;
        }}
        .metric-delta {{
            color: {MORADO_2024};
            font-size: 0.92rem;
            font-weight: 600;
            margin-top: 0.45rem;
        }}
        .editorial-note {{
            background: {BLANCO};
            border: 1px solid {GRIS_CLARO};
            border-radius: 16px;
            padding: 1.15rem 1.2rem;
            color: {TEXTO_OSCURO};
            line-height: 1.75;
        }}
        .method-card {{
            background: {BLANCO};
            border: 1px solid {GRIS_CLARO};
            border-radius: 16px;
            padding: 1.2rem 1.25rem;
        }}
        .method-title {{
            font-size: 1.15rem;
            font-weight: 700;
            color: {AZUL_2010};
            margin-bottom: 0.85rem;
        }}
        .method-copy {{
            color: {TEXTO_OSCURO};
            line-height: 1.75;
            margin-bottom: 1rem;
        }}
        .method-label {{
            color: {AZUL_2010};
            font-weight: 700;
            margin-bottom: 0.2rem;
        }}
        .method-value {{
            color: {TEXTO_OSCURO};
            line-height: 1.6;
            margin-bottom: 0.9rem;
        }}
        .method-list {{
            color: {TEXTO_OSCURO};
            margin: 0.2rem 0 0.9rem 1.1rem;
            line-height: 1.75;
        }}
        .soft-divider {{
            border-top: 1px solid {GRIS_CLARO};
            margin-top: 2.6rem;
            margin-bottom: 2.6rem;
        }}
        .footer-signature {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {AZUL_2010};
        }}
        .footer-phrase {{
            color: {MORADO_2024};
            font-size: 0.88rem;
            margin-top: 0.3rem;
        }}
        .footer-wrap {{
            border-top: 1px solid {GRIS_CLARO};
            padding-top: 1.4rem;
            margin-top: 0.2rem;
            text-align: center;
        }}
        .subtle-block-title {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {AZUL_2010};
            margin-bottom: 0.25rem;
        }}
        .subtle-block-copy {{
            color: {GRIS_SUAVE};
            font-size: 0.95rem;
            line-height: 1.65;
            margin-bottom: 0.75rem;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================
# Carga de datos
# ==============================
@st.cache_data
def load_cube() -> pd.DataFrame:
    df = pd.read_csv(CUBE_PATH)
    numeric_cols = [
        "year",
        "age",
        "expanded_cases",
        "weekday_weight_num",
        "weekday_weight_den",
        "weekend_weight_num",
        "weekend_weight_den",
        "commute_weekday_hours",
        "commute_weekday_minutes",
        "commute_weekend_hours",
        "commute_weekend_minutes",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data
def load_table1() -> pd.DataFrame:
    return pd.read_csv(TABLE1_PATH)


@st.cache_data
def load_dictionary() -> pd.DataFrame:
    return pd.read_csv(DICT_PATH)


@st.cache_data
def load_department_coords() -> pd.DataFrame:
    return pd.DataFrame(
        [{"department": k, "lat": v[0], "lon": v[1]} for k, v in DEPARTMENT_COORDS.items()]
    )


@st.cache_data
def load_lima_district_coords() -> pd.DataFrame:
    return pd.DataFrame(
        [{"district": k, "lat": v[0], "lon": v[1]} for k, v in LIMA_DISTRICT_COORDS.items()]
    )


# ==============================
# Helpers
# ==============================
def weighted_avg(num: pd.Series, den: pd.Series) -> float:
    den_sum = den.sum()
    if den_sum == 0 or pd.isna(den_sum):
        return float("nan")
    return float(num.sum() / den_sum)


def summarize_weighted(
    df: pd.DataFrame,
    group_col: str,
    num_col: str,
    den_col: str,
    value_name: str,
    extra_sum_cols: list[str] | None = None,
) -> pd.DataFrame:
    cols = [num_col, den_col] + (extra_sum_cols or [])
    grouped = df.groupby(group_col, dropna=False)[cols].sum().reset_index()
    grouped[value_name] = grouped[num_col] / grouped[den_col]
    grouped.loc[grouped[den_col].eq(0), value_name] = pd.NA
    return grouped.dropna(subset=[value_name])


def weighted_percentiles(values: pd.Series, weights: pd.Series, percentiles: list[int]) -> dict[str, float]:
    valid = values.notna() & weights.notna() & weights.gt(0)
    v = values.loc[valid].astype(float).to_numpy()
    w = weights.loc[valid].astype(float).to_numpy()
    if len(v) == 0:
        return {f"p{p}": float("nan") for p in percentiles}
    order = np.argsort(v)
    v = v[order]
    w = w[order]
    cum_w = np.cumsum(w)
    total_w = cum_w[-1]
    out: dict[str, float] = {}
    for p in percentiles:
        threshold = total_w * (p / 100)
        idx = int(np.searchsorted(cum_w, threshold, side="left"))
        idx = min(idx, len(v) - 1)
        out[f"p{p}"] = float(v[idx])
    return out


def build_weighted_bins(values: pd.Series, weights: pd.Series, upper: int = 240, step: int = 5) -> pd.DataFrame:
    valid = values.notna() & weights.notna() & weights.gt(0)
    v = values.loc[valid].astype(float)
    w = weights.loc[valid].astype(float)
    edges = np.arange(0, upper + step, step)
    hist, _ = np.histogram(v.clip(lower=0, upper=upper), bins=edges, weights=w)
    out = pd.DataFrame({"bin_start": edges[:-1], "bin_end": edges[1:], "weight": hist})
    total = out["weight"].sum()
    out["population_share"] = np.where(total > 0, out["weight"] / total, 0.0)
    out["bin_mid"] = (out["bin_start"] + out["bin_end"]) / 2
    return out


def section_intro(kicker: str, title: str, copy: str) -> None:
    st.markdown(f'<div class="section-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-copy">{copy}</div>', unsafe_allow_html=True)


def metric_card(label: str, value: str, delta: str | None = None) -> None:
    delta_html = f'<div class="metric-delta">{delta}</div>' if delta else ""
    st.markdown(
        f'''
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {delta_html}
        </div>
        ''',
        unsafe_allow_html=True,
    )


def style_figure(fig: go.Figure) -> go.Figure:
    fig.update_layout(
        plot_bgcolor=BLANCO,
        paper_bgcolor=BLANCO,
        font=dict(color=TEXTO_OSCURO, size=13),
        legend_title_text="",
        legend=dict(font=dict(color=TEXTO_OSCURO, size=13)),
        margin=dict(l=10, r=10, t=58, b=10),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=GRIS_CLARO,
        zeroline=False,
        linecolor=GRIS_LINEA,
        tickfont=dict(color=GRIS_SUAVE, size=12),
        title_font=dict(color=TEXTO_OSCURO, size=13),
    )
    fig.update_yaxes(
        showgrid=False,
        zeroline=False,
        linecolor=GRIS_LINEA,
        tickfont=dict(color=GRIS_SUAVE, size=12),
        title_font=dict(color=TEXTO_OSCURO, size=13),
    )
    return fig


# ==============================
# Preparacion de datos
# ==============================
cube = load_cube()
table1 = load_table1()
dictionary = load_dictionary()
dept_coords = load_department_coords()
lima_coords = load_lima_district_coords()

total_row = table1.loc[table1["category"].eq("Total")].iloc[0]
overview_categories = ["Total", "Hombre", "Mujer", "Urbano", "Rural"]
overview_df = table1.loc[table1["category"].isin(overview_categories)].copy()

# ==============================
# Seccion 1 - Hook
# ==============================
with st.container():
    st.markdown('<div class="hero-wrap">', unsafe_allow_html=True)
    st.markdown('<div class="hero-kicker">Tiempo, ciudad y trabajo</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-title">No es solo tráfico.<br>Es tiempo de vida que se va.</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-subtitle">Entre 2010 y 2024, el tiempo promedio de traslado al trabajo en Perú aumentó con fuerza. En Lima, esa presión se vuelve aún más visible: no solo moldea la movilidad, también redefine el costo cotidiano de trabajar, coordinar y volver a casa.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="hero-quote">Cuando el viaje diario se alarga, la ciudad deja de ser solo un espacio de circulación. Se convierte en una fricción constante sobre el tiempo, el bienestar y la vida cotidiana.</div>',
        unsafe_allow_html=True,
    )
    st.markdown('</div>', unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        metric_card("Promedio semanal 2010", f"{total_row['weekday_2010']:.2f} h")
    with m2:
        metric_card("Promedio semanal 2024", f"{total_row['weekday_2024']:.2f} h", f"+{total_row['weekday_var_pct']:.1f}%")
    with m3:
        metric_card("Promedio fin de semana 2010", f"{total_row['weekend_2010']:.2f} h")
    with m4:
        metric_card("Promedio fin de semana 2024", f"{total_row['weekend_2024']:.2f} h", f"+{total_row['weekend_var_pct']:.1f}%")

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 2 - Evidencia principal
# ==============================
with st.container():
    section_intro(
        "La evidencia central",
        "El traslado al trabajo se alargó",
        "La señal es clara: el tiempo de viaje creció entre 2010 y 2024. No ocurre con la misma intensidad en todos los grupos, pero la dirección es la misma.",
    )

    compare_mode = st.selectbox("Mirada", ["Semana", "Fin de semana"], index=0)
    value_2010 = "weekday_2010" if compare_mode == "Semana" else "weekend_2010"
    value_2024 = "weekday_2024" if compare_mode == "Semana" else "weekend_2024"
    var_col = "weekday_var_pct" if compare_mode == "Semana" else "weekend_var_pct"

    evidence_long = overview_df[["category", value_2010, value_2024]].melt(
        id_vars="category",
        var_name="year",
        value_name="hours",
    )
    evidence_long["year"] = evidence_long["year"].map({value_2010: "2010", value_2024: "2024"})

    fig_main = px.bar(
        evidence_long,
        x="category",
        y="hours",
        color="year",
        barmode="group",
        color_discrete_map={"2010": AZUL_2010, "2024": MORADO_2024},
        labels={"category": "", "hours": "Horas por día", "year": ""},
        title="Más tiempo para llegar al trabajo",
    )
    fig_main.update_traces(marker_line_width=0)
    for _, row in overview_df.iterrows():
        fig_main.add_annotation(
            x=row["category"],
            y=max(row[value_2010], row[value_2024]) + 0.08,
            text=f"+{row[var_col]:.0f}%",
            showarrow=False,
            font=dict(color=MORADO_2024, size=12),
        )
    fig_main = style_figure(fig_main)
    st.plotly_chart(fig_main, width="stretch")

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 3 - Insight interpretado
# ==============================
with st.container():
    section_intro(
        "Lo que significa",
        "Moverse cuesta más",
        "No es solo un problema de tránsito. Cuando el trayecto diario se alarga, también se encarece el tiempo que queda para descansar, cuidar, estudiar o simplemente ordenar mejor la vida cotidiana.",
    )
    st.markdown(
        '''
        <div class="editorial-note">
        En una ciudad como Lima, este aumento no se vive como una estadística abstracta. Se vive como salidas más tempranas, retornos más tarde y menos margen para casi todo lo que ocurre fuera del trabajo.
        </div>
        ''',
        unsafe_allow_html=True,
    )

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 4 - Exploracion guiada
# ==============================
with st.container():
    section_intro(
        "La desigualdad del trayecto",
        "La ciudad no se mueve igual para todos",
        "La exploración aquí es guiada y breve. La idea no es abrir un panel técnico, sino dejar ver dónde se concentra una mayor carga de tiempo.",
    )

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        years = st.multiselect("Año", sorted(cube["year"].dropna().unique()), default=[2024])
    with f2:
        sex_filter = st.multiselect("Sexo", sorted(cube["sex"].dropna().unique()), default=sorted(cube["sex"].dropna().unique()))
    with f3:
        area_filter = st.multiselect("Ámbito", sorted(cube["area_group"].dropna().unique()), default=sorted(cube["area_group"].dropna().unique()))
    with f4:
        metric_filter = st.selectbox("Bloque", ["Semana", "Fin de semana"], index=0)

    filtered = cube[
        cube["year"].isin(years)
        & cube["sex"].isin(sex_filter)
        & cube["area_group"].isin(area_filter)
    ].copy()

    num_col = "weekday_weight_num" if metric_filter == "Semana" else "weekend_weight_num"
    den_col = "weekday_weight_den" if metric_filter == "Semana" else "weekend_weight_den"

    age_summary = summarize_weighted(filtered, "age_group", num_col, den_col, "hours")
    sector_summary = summarize_weighted(filtered, "economic_sector_group", num_col, den_col, "hours")
    sector_summary = sector_summary.sort_values("hours", ascending=False).head(10)

    g1, g2 = st.columns(2)
    with g1:
        fig_age = px.bar(
            age_summary.sort_values("hours"),
            x="hours",
            y="age_group",
            orientation="h",
            color_discrete_sequence=[AZUL_2010],
            labels={"hours": f"Horas ({metric_filter.lower()})", "age_group": "Grupo de edad"},
            title="La carga cambia con la edad",
        )
        fig_age.update_traces(marker_line_width=0)
        fig_age = style_figure(fig_age)
        st.plotly_chart(fig_age, width="stretch")

    with g2:
        fig_sector = px.bar(
            sector_summary.sort_values("hours"),
            x="hours",
            y="economic_sector_group",
            orientation="h",
            color_discrete_sequence=[AZUL_MEDIO],
            labels={"hours": f"Horas ({metric_filter.lower()})", "economic_sector_group": "Sector"},
            title="Algunos sectores cargan más tiempo",
        )
        fig_sector.update_traces(marker_line_width=0)
        fig_sector = style_figure(fig_sector)
        st.plotly_chart(fig_sector, width="stretch")

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 5 - Geografia
# ==============================
with st.container():
    section_intro(
        "La geografía del problema",
        "Lima concentra la presión",
        "La geografía disponible en la base pública permite ver el patrón departamental de 2024. Debajo, una vista distrital de Lima Metro ayuda a bajar un nivel más y ver dónde el tiempo de traslado es más exigente.",
    )

    geo = cube.loc[cube["year"].eq(2024)].copy()
    geo_summary = summarize_weighted(
        geo,
        "department",
        "weekday_weight_num",
        "weekday_weight_den",
        "weekday_hours",
        extra_sum_cols=["expanded_cases"],
    )
    geo_map = geo_summary.merge(dept_coords, on="department", how="left")

    lima_mask = geo["department"].isin(["LIMA", "CALLAO"])
    rest_mask = geo["department"].notna() & ~geo["department"].isin(["LIMA", "CALLAO"])
    lima_hours = weighted_avg(geo.loc[lima_mask, "weekday_weight_num"], geo.loc[lima_mask, "weekday_weight_den"])
    rest_hours = weighted_avg(geo.loc[rest_mask, "weekday_weight_num"], geo.loc[rest_mask, "weekday_weight_den"])
    gap_pct = ((lima_hours / rest_hours) - 1) * 100 if pd.notna(lima_hours) and pd.notna(rest_hours) and rest_hours != 0 else np.nan

    geo_left, geo_right = st.columns([1.2, 0.85])
    with geo_left:
        fig_map = px.scatter_geo(
            geo_map,
            lat="lat",
            lon="lon",
            size="expanded_cases",
            color="weekday_hours",
            color_continuous_scale=[GRIS_CLARO, AZUL_ELECTRICO, MORADO_2024],
            hover_name="department",
            hover_data={"weekday_hours": ":.2f", "expanded_cases": ":,.0f", "lat": False, "lon": False},
            labels={"weekday_hours": "Horas en semana"},
            title="Perú, con una intensidad visible alrededor de Lima",
        )
        fig_map.update_geos(
            projection_type="mercator",
            center={"lat": -10.0, "lon": -75.0},
            lonaxis_range=[-82, -68],
            lataxis_range=[-20, 1],
            showland=True,
            landcolor="rgb(250,250,250)",
            showcountries=True,
            countrycolor=GRIS_LINEA,
            showcoastlines=True,
            coastlinecolor=GRIS_LINEA,
            bgcolor=BLANCO,
        )
        fig_map.update_layout(
            paper_bgcolor=BLANCO,
            margin=dict(l=0, r=0, t=45, b=0),
            font=dict(color=TEXTO_OSCURO),
            height=420,
        )
        st.plotly_chart(fig_map, width="stretch")

    with geo_right:
        fig_lima = px.bar(
            pd.DataFrame({"grupo": ["Lima Metro", "Resto del país"], "horas": [lima_hours, rest_hours]}),
            x="grupo",
            y="horas",
            color="grupo",
            color_discrete_map={"Lima Metro": MORADO_2024, "Resto del país": AZUL_2010},
            labels={"grupo": "", "horas": "Horas en semana"},
            title="Lima carga un peso mayor",
        )
        fig_lima.update_traces(marker_line_width=0)
        fig_lima = style_figure(fig_lima)
        fig_lima.update_layout(showlegend=False, height=320)
        fig_lima.add_annotation(
            x=0.5,
            y=max(lima_hours, rest_hours) + 0.08,
            text=f"Brecha: +{gap_pct:.1f}%",
            showarrow=False,
            font=dict(color=MORADO_2024, size=12),
        )
        st.plotly_chart(fig_lima, width="stretch")

        st.markdown(
            f'''
            <div class="editorial-note">
            En 2024, el promedio ponderado de traslado en días de semana es <b>{lima_hours:.2f} horas</b> en Lima Metro frente a <b>{rest_hours:.2f} horas</b> en el resto del país. El problema es nacional, pero su intensidad se ve con más claridad alrededor de la capital.
            </div>
            ''',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="subtle-block-title">Lima, distrito por distrito</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="subtle-block-copy">Una vista más cercana ayuda a identificar dónde el costo cotidiano del trayecto se vuelve más exigente dentro de Lima Metropolitana.</div>',
        unsafe_allow_html=True,
    )
    lima_districts = geo.loc[geo["district"].isin(LIMA_DISTRICT_COORDS.keys())].copy()
    lima_summary = summarize_weighted(
        lima_districts,
        "district",
        "weekday_weight_num",
        "weekday_weight_den",
        "weekday_hours",
        extra_sum_cols=["expanded_cases"],
    )
    lima_map = lima_summary.merge(lima_coords, on="district", how="left")
    map_col, rank_col = st.columns([1.2, 0.8])

    with map_col:
        fig_lima_map = px.scatter_mapbox(
            lima_map,
            lat="lat",
            lon="lon",
            size="expanded_cases",
            color="weekday_hours",
            color_continuous_scale=[GRIS_CLARO, AZUL_ELECTRICO, MORADO_2024],
            hover_name="district",
            hover_data={"weekday_hours": ":.2f", "expanded_cases": ":,.0f", "lat": False, "lon": False},
            zoom=9.3,
            center={"lat": -12.07, "lon": -77.04},
            mapbox_style="carto-positron",
            title="Lima Metro: los distritos no cargan el mismo tiempo de viaje",
            labels={"weekday_hours": "Horas en semana"},
            size_max=22,
        )
        fig_lima_map.update_layout(
            paper_bgcolor=BLANCO,
            margin=dict(l=0, r=0, t=45, b=0),
            font=dict(color=TEXTO_OSCURO, size=13),
            coloraxis_colorbar=dict(title=dict(text="Horas", font=dict(color=TEXTO_OSCURO)), tickfont=dict(color=GRIS_SUAVE)),
            height=420,
        )
        st.plotly_chart(fig_lima_map, width="stretch")

    with rank_col:
        top_districts = lima_map.sort_values("weekday_hours", ascending=False).head(10).copy()
        top_districts["ranking"] = range(1, len(top_districts) + 1)
        st.markdown('<div class="subtle-block-title">Ranking distrital</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="subtle-block-copy">Los distritos de este ranking concentran los tiempos promedio más altos en días de semana dentro de la muestra observada.</div>',
            unsafe_allow_html=True,
        )
        fig_rank = px.bar(
            top_districts.sort_values("weekday_hours"),
            x="weekday_hours",
            y="district",
            orientation="h",
            color_discrete_sequence=[MORADO_2024],
            labels={"weekday_hours": "Horas", "district": "Distrito"},
            title="Donde el trayecto toma más tiempo",
        )
        fig_rank.update_traces(marker_line_width=0)
        fig_rank = style_figure(fig_rank)
        fig_rank.update_layout(height=420)
        st.plotly_chart(fig_rank, width="stretch")

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 6 - Distribucion
# ==============================
with st.container():
    section_intro(
        "Más allá del promedio",
        "La cola larga también importa",
        "El promedio resume, pero no agota la historia. Una parte relevante de la distribución enfrenta trayectos muy largos, por encima del centro de la curva.",
    )

    dist_year = st.selectbox("Año de la distribución", [2010, 2024], index=1, key="distribution_year")
    dist_df = cube.loc[cube["year"].eq(dist_year)].copy()
    bins_df = build_weighted_bins(dist_df["commute_weekday_minutes"], dist_df["expanded_cases"], upper=240, step=5)
    dist_positive = dist_df.loc[dist_df["commute_weekday_minutes"].gt(0)].copy()
    pct = weighted_percentiles(dist_positive["commute_weekday_minutes"], dist_positive["expanded_cases"], [25, 50, 75, 90, 95])
    pct_df = pd.DataFrame({
        "percentil": ["p25", "p50", "p75", "p90", "p95"],
        "minutos": [pct["p25"], pct["p50"], pct["p75"], pct["p90"], pct["p95"]],
    })

    d1, d2 = st.columns([1.45, 0.8])
    with d1:
        fig_hist = px.area(
            bins_df,
            x="bin_mid",
            y="population_share",
            color_discrete_sequence=[MORADO_2024 if dist_year == 2024 else AZUL_2010],
            labels={"bin_mid": "Minutos", "population_share": "Participacion"},
            title="El promedio no muestra toda la presión del trayecto",
        )
        fig_hist = style_figure(fig_hist)
        st.plotly_chart(fig_hist, width="stretch")

    with d2:
        st.markdown(
            '<div class="editorial-note"><b>Referencias ponderadas.</b> Estos percentiles usan factores de expansión y se calculan solo entre quienes registran traslado positivo en días de semana.</div>',
            unsafe_allow_html=True,
        )
        st.dataframe(pct_df, width="stretch", hide_index=True)

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 7 - Construccion profesional
# ==============================
with st.container():
    section_intro("Marco de construcción", "", "")

    t1, t2 = st.columns([1.08, 1])
    with t1:
        st.markdown(
            f'''
            <div class="method-card">
                <div class="method-title">Marco de construcción</div>
                <div class="method-copy">
                    Este tablero parte del documento de trabajo de Nikita Céspedes-Reynaga y replica sus principales indicadores utilizando las bases de la ENUT 2010 y ENUT 2024.
                </div>
                <div class="method-copy" style="margin-bottom:1.1rem;">
                    El objetivo no es reinterpretar los resultados, sino reconstruirlos de forma consistente y hacerlos explorables, manteniendo la lógica conceptual del estudio original.
                </div>
                <div class="method-label">Fuente</div>
                <div class="method-value">ENUT 2010 y ENUT 2024, procesadas en Python.</div>
                <div class="method-label">Documento de referencia</div>
                <div class="method-value">{PAPER_URL}</div>
                <div class="method-label">Repositorio (código y procesamiento)</div>
                <div class="method-value">{REPO_URL}</div>
                <div class="method-label">Enfoque metodológico</div>
                <ul class="method-list">
                    <li>Armonización de variables entre ambas encuestas (2010-2024)</li>
                    <li>Construcción de métricas comparables en el tiempo</li>
                    <li>Uso de ponderadores para estimaciones representativas</li>
                    <li>Enfoque en tiempo de traslado al trabajo (ida y vuelta)</li>
                    <li>Restricción a observaciones con tiempo de desplazamiento positivo</li>
                </ul>
                <div class="method-label">Nota</div>
                <div class="method-value" style="margin-bottom:0;">
                    Los resultados presentados buscan ser consistentes con el documento original, aunque pueden existir diferencias menores derivadas de decisiones de procesamiento, limpieza o agregación.<br><br>
                    La intención es hacer explícito el proceso y permitir su revisión, no reemplazar la fuente original.
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )
    with t2:
        with st.expander("Abrir diccionario de datos"):
            st.dataframe(dictionary, width="stretch", hide_index=True)

st.markdown('<div class="soft-divider"></div>', unsafe_allow_html=True)

# ==============================
# Seccion 8 - Firma
# ==============================
with st.container():
    st.markdown('<div class="footer-wrap"><div class="footer-signature">Juan Romero</div><div class="footer-phrase">Dato + relato = mayor impacto</div></div>', unsafe_allow_html=True)
