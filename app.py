"""
Dashboard EDA universal
=======================
Sube cualquier CSV (o Excel), diagnostica su calidad, límpialo paso a paso
y explóralo con filtros, tablas dinámicas y gráficos interactivos.

Ejecutar:  streamlit run app.py
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import tema as configuracion_tema
from utils import carga, diagnostico, graficos, limpieza, reporte_pdf
from utils.carga import (
    BOOLEANA, CATEGORICA, FECHA, IDENTIFICADOR, NUMERICA, TEXTO,
    columnas_por_tipo, detectar_tipo, es_texto,
)
from utils.graficos import AGREGACIONES, CONTEO, FRECUENCIAS, estilo

# Tema independiente para cada sesión. Los datos y el historial no se modifican.
if "tema_visual" not in st.session_state:
    st.session_state.tema_visual = configuracion_tema.TEMA_PREDETERMINADO

tema = configuracion_tema.obtener_tema(st.session_state.tema_visual)

# Conserva el mecanismo de configuración de Streamlit de la app original.
for _opcion, _valor in {
    "theme.base": "dark" if tema.MODO_OSCURO else "light",
    "theme.primaryColor": tema.COLOR_PRINCIPAL,
    "theme.backgroundColor": tema.COLOR_FONDO,
    "theme.secondaryBackgroundColor": tema.COLOR_TARJETAS,
    "theme.textColor": tema.COLOR_TEXTO,
}.items():
    try:
        st._config.set_option(_opcion, _valor)
    except Exception:
        pass

st.set_page_config(page_title=tema.TITULO, page_icon=tema.ICONO, layout="wide")

# ============================================================================
# Estilos (los colores y textos se editan en tema.py, no aquí)
# ============================================================================
_SOMBRA_TARJETA = "0 9px 26px rgba(15,23,42,.06)" if tema.SOMBRAS else "none"
_SOMBRA_ENCABEZADO = "0 22px 50px rgba(15, 23, 42, 0.18)" if tema.SOMBRAS else "none"
_FUENTE_URL = tema.FUENTE.strip().replace(" ", "+")
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family={_FUENTE_URL}:wght@400;500;600;700;800&display=swap');
    html, body, .stApp,
    .stApp *:not([data-testid="stIconMaterial"]):not([class*="material"]):not(code):not(pre):not(pre *) {{
        font-family: "{tema.FUENTE}", sans-serif;
    }}
    .stApp {{ background: {tema.COLOR_FONDO}; color: {tema.COLOR_TEXTO}; }}
    [data-testid="stHeader"] {{ background: {tema.COLOR_FONDO}; }}
    .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ color: {tema.COLOR_TITULOS}; }}
    .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"],
    .stApp [data-testid="stMetricValue"] {{ color: {tema.COLOR_TEXTO}; }}
    .stApp [data-testid="stCaptionContainer"] {{ color: {tema.COLOR_TEXTO_SECUNDARIO}; }}
    .stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"],
    .stApp [data-baseweb="textarea"], .stApp [data-testid="stFileUploaderDropzone"] {{
        background: {tema.COLOR_TARJETAS}; color: {tema.COLOR_TEXTO};
    }}
    .stApp input, .stApp textarea {{ color: {tema.COLOR_TEXTO}; }}
    .stButton > button, .stDownloadButton > button {{
        background: {tema.COLOR_TARJETAS}; color: {tema.COLOR_TEXTO}; border-color: {tema.COLOR_BORDES};
    }}
    .main .block-container {{ max-width: 1450px; padding-top: 1.4rem; }}
    .encabezado {{
        border-radius: {tema.REDONDEO + 6}px; padding: 1.8rem 2.2rem; color: {tema.ENCABEZADO_COLOR_TEXTO};
        margin-bottom: 1rem;
        background: linear-gradient(125deg, {tema.ENCABEZADO_COLOR_1}, {tema.ENCABEZADO_COLOR_2} 58%, {tema.ENCABEZADO_COLOR_3});
        box-shadow: {_SOMBRA_ENCABEZADO};
    }}
    .encabezado h1 {{ margin: 0; font-size: clamp(1.8rem, 3.5vw, 2.7rem); font-weight: 800;
                      color: {tema.ENCABEZADO_COLOR_TEXTO}; }}
    .encabezado p {{ max-width: 900px; margin: .6rem 0 0; color: {tema.ENCABEZADO_COLOR_TEXTO}; opacity: .88; }}
    div[data-testid="stMetric"] {{
        background: {tema.COLOR_TARJETAS}; border: 1px solid {tema.COLOR_BORDES}; border-radius: {tema.REDONDEO}px;
        padding: .9rem 1rem; box-shadow: {_SOMBRA_TARJETA};
    }}
    div[data-testid="stPlotlyChart"] {{
        background: {tema.COLOR_TARJETAS}; border: 1px solid {tema.COLOR_BORDES}; border-radius: {tema.REDONDEO + 2}px;
        padding: .5rem; box-shadow: {_SOMBRA_TARJETA};
    }}
    .titulo-seccion {{ font-size: 1.3rem; font-weight: 800; color: {tema.COLOR_TITULOS}; margin: .6rem 0 .1rem; }}
    .desc-seccion {{ color: {tema.COLOR_TEXTO_SECUNDARIO}; margin-bottom: .9rem; }}
    [data-testid="stSidebar"] {{ background: {tema.COLOR_TARJETAS}; border-right: 1px solid {tema.COLOR_BORDES}; }}
    .stButton > button[kind="primary"], .stDownloadButton > button {{
        background: {tema.COLOR_PRINCIPAL}; border-color: {tema.COLOR_PRINCIPAL}; color: {"#06281E" if tema.MODO_OSCURO else "#FFFFFF"};
    }}
    .stTabs [aria-selected="true"] {{ color: {tema.COLOR_PRINCIPAL}; }}
    .stTabs [data-baseweb="tab-highlight"] {{ background-color: {tema.COLOR_PRINCIPAL}; }}
    .pie-pagina {{ text-align: center; color: {tema.COLOR_TEXTO_SECUNDARIO}; font-size: .82rem; margin-top: 2rem; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def titulo(texto: str, descripcion: str = "") -> None:
    st.markdown(f'<div class="titulo-seccion">{texto}</div>', unsafe_allow_html=True)
    if descripcion:
        st.markdown(f'<div class="desc-seccion">{descripcion}</div>', unsafe_allow_html=True)


def fmt(valor: float, decimales: int = 0) -> str:
    """Formato colombiano: 1.234.567,89"""
    if valor is None or (isinstance(valor, float) and np.isnan(valor)):
        return "—"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def grafico(fig, clave: str, alto: int = 420):
    fig = estilo(fig, alto)
    fig.update_layout(
        template="plotly_dark" if tema.MODO_OSCURO else "plotly_white",
        paper_bgcolor=tema.COLOR_TARJETAS, plot_bgcolor=tema.COLOR_TARJETAS,
        font=dict(family=tema.FUENTE, size=tema.TAMANO_TEXTO_GRAFICOS, color=tema.COLOR_TEXTO),
        title_font_color=tema.COLOR_TITULOS, legend_font_color=tema.COLOR_TEXTO,
        colorway=tema.PALETA,
    )
    fig.update_xaxes(gridcolor=tema.COLOR_BORDES, zerolinecolor=tema.COLOR_BORDES,
                     tickfont_color=tema.COLOR_TEXTO, title_font_color=tema.COLOR_TEXTO)
    fig.update_yaxes(gridcolor=tema.COLOR_BORDES, zerolinecolor=tema.COLOR_BORDES,
                     tickfont_color=tema.COLOR_TEXTO, title_font_color=tema.COLOR_TEXTO)
    st.plotly_chart(fig, width="stretch", key=clave, theme=None)
    return fig


def multiselect(contenedor, *args, **kwargs):
    """st.multiselect con el texto de ayuda en español."""
    kwargs.setdefault("placeholder", "Elige una o varias opciones")
    return contenedor.multiselect(*args, **kwargs)


# ============================================================================
# Estado de la sesión
# ============================================================================
@st.cache_data(show_spinner="Leyendo el archivo…")
def leer(contenido: bytes, nombre: str, sep: str | None, cod: str | None):
    return carga.leer_archivo(contenido, nombre, sep, cod)


def iniciar_datos(df: pd.DataFrame, info: carga.InfoLectura, fuente_id: str) -> None:
    st.session_state.update(
        fuente_id=fuente_id,
        original=df,
        df=df,
        info=info,
        historial=[],
        pila=[],
    )


def aplicar(titulo_paso: str, codigo: str) -> None:
    try:
        nuevo, paso = limpieza.ejecutar(st.session_state.df, titulo_paso, codigo)
    except Exception as exc:  # el estudiante ve el error en lugar de romper la app
        st.error(f"No se pudo aplicar: {exc}")
        return
    st.session_state.pila.append(st.session_state.df)
    st.session_state.df = nuevo
    st.session_state.historial.append(paso)
    st.session_state.mensaje = f"✅ {paso.titulo} — {paso.resumen()}"
    for clave in [k for k in st.session_state if str(k).startswith("lim_")]:
        del st.session_state[clave]
    st.rerun()


def deshacer() -> None:
    if st.session_state.pila:
        st.session_state.df = st.session_state.pila.pop()
        paso = st.session_state.historial.pop()
        st.session_state.mensaje = f"↩️ Se deshizo: {paso.titulo}"


def reiniciar() -> None:
    st.session_state.df = st.session_state.original
    st.session_state.historial = []
    st.session_state.pila = []
    st.session_state.mensaje = "🔄 Datos restaurados al archivo original."


# ============================================================================
# Barra lateral: fuente de datos
# ============================================================================
with st.sidebar.popover("🎨 Cambiar tema", width="stretch"):
    st.radio(
        "Selecciona el estilo", list(configuracion_tema.TEMAS),
        key="tema_visual",
        format_func=lambda nombre: {"Claro": "☀️ Claro", "Oscuro": "🌙 Oscuro", "Cálido": "🍂 Cálido"}[nombre],
    )
    st.caption("El cambio se conserva durante esta sesión.")

st.sidebar.markdown("## 📂 Fuente de datos")
archivo = st.sidebar.file_uploader("Archivo CSV, TXT o Excel", type=["csv", "txt", "tsv", "xlsx", "xls"])

with st.sidebar.expander("⚙️ Opciones de lectura"):
    sep_txt = st.selectbox("Separador", list(carga.SEPARADORES))
    cod_txt = st.selectbox("Codificación", carga.CODIFICACIONES)
    st.caption("Déjalo en automático. Cámbialo solo si las columnas se ven mal.")
sep = carga.SEPARADORES[sep_txt]
cod = None if cod_txt == "Automática" else cod_txt

contenido, nombre = (archivo.getvalue(), archivo.name) if archivo is not None else (None, None)

st.markdown(
    f"""
    <div class="encabezado">
        <h1>{tema.ICONO} {tema.TITULO}</h1>
        <p>{tema.SUBTITULO}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if contenido is None:
    st.info("👈 Sube un archivo CSV o Excel en la barra lateral para comenzar.")
    st.markdown(
        """
        **¿Qué puedes hacer aquí?**
        1. 📋 **Resumen**: ver qué columnas tiene y de qué tipo es cada una.
        2. 🩺 **Diagnóstico**: encontrar nulos, duplicados, atípicos y errores de formato.
        3. 🧹 **Limpieza**: corregir los problemas con un clic o paso a paso.
        4. 🔎 **Explorar**: filtrar, ordenar y agrupar como en una tabla dinámica.
        5. 📊 **Dashboard** y 🎨 **Constructor**: crear gráficos interactivos.
        6. 💾 **Exportar**: descargar los datos limpios, el reporte PDF y el script de Python.

        ¿Necesitas datos para practicar? Usa los archivos de la carpeta `datasets/` del repositorio.
        """
    )
    st.stop()

fuente_id = f"{nombre}|{len(contenido)}|{sep}|{cod}"
if st.session_state.get("fuente_id") != fuente_id:
    try:
        df_leido, info_leida = leer(contenido, nombre, sep, cod)
    except Exception as exc:
        st.error(f"No fue posible leer el archivo: {exc}")
        st.stop()
    if df_leido.shape[1] == 1:
        st.warning("El archivo quedó con una sola columna: quizá el separador no es el correcto. "
                   "Prueba otro en *Opciones de lectura*.")
    iniciar_datos(df_leido, info_leida, fuente_id)

if msg := st.session_state.pop("mensaje", None):
    st.toast(msg)

df: pd.DataFrame = st.session_state.df
original: pd.DataFrame = st.session_state.original
info: carga.InfoLectura = st.session_state.info
historial: list[limpieza.Paso] = st.session_state.historial
tipos = columnas_por_tipo(df)

# Si cambian las columnas (se eliminó o renombró alguna), se reinician los controles
firma = tuple((c, str(df[c].dtype)) for c in df.columns)
if st.session_state.get("firma_columnas") != firma:
    prefijos = ("exp_", "dash_", "cg_", "kpi_", "fil_", "filtro_", "diag_")
    for clave in [k for k in st.session_state if str(k).startswith(prefijos)]:
        del st.session_state[clave]
    st.session_state.firma_columnas = firma


# ============================================================================
# Barra lateral: filtros dinámicos (se crean según el tipo de cada columna)
# ============================================================================
def filtros_laterales(datos: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.markdown("---")
    st.sidebar.markdown("## 🔎 Filtros")
    elegidas = multiselect(st.sidebar, 
        "Columnas para filtrar",
        [c for c in datos.columns if detectar_tipo(datos[c]) != carga.VACIA],
        key="filtro_columnas",
        help="Los filtros afectan Explorar, Dashboard y Constructor (no la limpieza).",
    )
    filtrado = datos
    for col in elegidas:
        serie = datos[col]
        tipo = detectar_tipo(serie)
        if tipo == FECHA:
            fechas = serie.dropna()
            ini, fin = fechas.min().date(), fechas.max().date()
            rango = st.sidebar.date_input(col, (ini, fin), min_value=ini, max_value=fin, key=f"fil_{col}")
            if isinstance(rango, tuple) and len(rango) == 2:
                filtrado = filtrado[filtrado[col].dt.date.between(*rango)]
        elif tipo in (NUMERICA, IDENTIFICADOR) and pd.api.types.is_numeric_dtype(serie):
            mn, mx = float(serie.min()), float(serie.max())
            if mn == mx:
                st.sidebar.caption(f"{col}: todos los valores son {fmt(mn, 2)}")
                continue
            es_entero = pd.api.types.is_integer_dtype(serie) or bool((serie.dropna() % 1 == 0).all())
            if es_entero:
                sel = st.sidebar.slider(col, int(mn), int(mx), (int(mn), int(mx)), key=f"fil_{col}")
            else:
                sel = st.sidebar.slider(col, mn, mx, (mn, mx), key=f"fil_{col}")
            completo = sel[0] <= mn and sel[1] >= mx
            mascara = filtrado[col].between(*sel)
            if completo:
                mascara |= filtrado[col].isna()
            filtrado = filtrado[mascara]
        elif tipo in (CATEGORICA, BOOLEANA) or serie.nunique() <= 60:
            opciones = sorted(serie.dropna().astype(str).unique())
            sel = multiselect(st.sidebar, col, opciones, key=f"fil_{col}", placeholder="Todos")
            if sel:
                filtrado = filtrado[filtrado[col].astype(str).isin(sel)]
        else:
            texto = st.sidebar.text_input(f"{col} contiene…", key=f"fil_{col}")
            if texto:
                filtrado = filtrado[filtrado[col].astype(str).str.contains(texto, case=False, na=False, regex=False)]
    st.sidebar.metric("Registros después de filtrar", fmt(len(filtrado)))
    return filtrado


filtrado = filtros_laterales(df)

st.caption(
    f"Fuente: **{info.nombre}** · "
    + (f"separador **{carga.NOMBRES_SEPARADOR.get(info.separador, info.separador)}** · codificación **{info.codificacion}** · "
       if not info.es_excel else "Excel · ")
    + f"original **{fmt(len(original))} × {original.shape[1]}** · actual **{fmt(len(df))} × {df.shape[1]}** · "
    f"pasos de limpieza: **{len(historial)}**"
)

(tab_resumen, tab_diag, tab_limpieza, tab_explorar, tab_dash, tab_constructor, tab_export) = st.tabs(
    ["📋 Resumen", "🩺 Diagnóstico", "🧹 Limpieza", "🔎 Explorar", "📊 Dashboard",
     "🎨 Constructor de gráficos", "💾 Exportar"]
)

# ============================================================================
# 1. RESUMEN
# ============================================================================
with tab_resumen:
    titulo("Vista general del dataset", "Tamaño, tipos de columna detectados y primeras filas.")
    celdas = df.size or 1
    m = st.columns(6)
    m[0].metric("Filas", fmt(len(df)), delta=fmt(len(df) - len(original)) if len(df) != len(original) else None)
    m[1].metric("Columnas", df.shape[1], delta=df.shape[1] - original.shape[1] if df.shape[1] != original.shape[1] else None)
    m[2].metric("Celdas nulas", f"{fmt(df.isna().sum().sum() / celdas * 100, 1)} %")
    m[3].metric("Filas duplicadas", fmt(df.duplicated().sum()))
    m[4].metric("Numéricas", len(tipos[NUMERICA]))
    m[5].metric("Categóricas / fecha", f"{len(tipos[CATEGORICA]) + len(tipos[BOOLEANA])} / {len(tipos[FECHA])}")

    st.markdown("#### Columnas y tipos detectados")
    st.caption("🔢 numérica · 🏷️ categórica · 📅 fecha · ✅ sí/no · 🆔 identificador · 📝 texto libre · ⬜ vacía. "
               "La columna *sugerencia* avisa cuando un texto en realidad son números o fechas.")
    perfil = carga.perfil_columnas(df)
    st.dataframe(
        perfil, width="stretch", hide_index=True,
        column_config={"% nulos": st.column_config.ProgressColumn("% nulos", min_value=0, max_value=100, format="%.1f %%")},
    )

    c1, c2 = st.columns([3, 1])
    with c2:
        ver = st.radio("Ver datos", ["Actuales", "Originales"], horizontal=True)
        n_filas = st.slider("Filas a mostrar", 5, 100, 15)
    with c1:
        st.markdown("#### Primeras filas")
        st.dataframe((df if ver == "Actuales" else original).head(n_filas), width="stretch")

# ============================================================================
# 2. DIAGNÓSTICO
# ============================================================================
with tab_diag:
    titulo("Diagnóstico de calidad", "Lo que habría que corregir antes de analizar. Cada aviso indica dónde arreglarlo.")
    iconos = {"error": "🔴", "aviso": "🟡", "info": "🔵"}
    lista = diagnostico.sugerencias(df)
    with st.container(border=True):
        st.markdown(f"**{len(lista)} hallazgos**")
        for nivel, texto in lista:
            st.markdown(f"{iconos[nivel]} {texto}")

    nulos = diagnostico.resumen_nulos(df)
    con_nulos = nulos[nulos["nulos"] > 0]
    d1, d2 = st.columns(2)
    with d1:
        if con_nulos.empty:
            st.success("No hay valores nulos. 🎉")
        else:
            fig = px.bar(con_nulos.sort_values("% nulos"), x="% nulos", y="columna", orientation="h",
                         text="% nulos", title="Porcentaje de nulos por columna",
                         hover_data={"nulos": True})
            fig.update_traces(texttemplate="%{text:.1f} %", marker_color=graficos.PALETA[0])
            grafico(fig, "diag_nulos", alto=max(300, 32 * len(con_nulos) + 120))
    with d2:
        if not con_nulos.empty:
            muestra = df.head(400) if len(df) > 400 else df
            matriz = muestra.isna().astype(int).T
            fig = px.imshow(matriz, aspect="auto", color_continuous_scale=[tema.COLOR_TARJETAS, "#DC2626"],
                            title=f"Mapa de nulos (rojo = vacío, primeras {len(muestra)} filas)",
                            labels=dict(x="fila", y="columna", color="nulo"))
            fig.update_layout(coloraxis_showscale=False)
            grafico(fig, "diag_mapa_nulos", alto=max(300, 26 * df.shape[1] + 120))

    st.markdown("#### Valores atípicos (método IQR)")
    atip = diagnostico.resumen_atipicos(df)
    if atip.empty:
        st.caption("No hay columnas numéricas para revisar.")
    else:
        a1, a2 = st.columns([1.1, 1])
        a1.dataframe(atip, width="stretch", hide_index=True)
        col_box = a2.selectbox("Ver la distribución de", atip["columna"].tolist(), key="diag_box")
        fig = px.box(df, y=col_box, points="outliers", title=f"Caja de {col_box}")
        with a2:
            grafico(fig, "diag_box_fig", alto=340)

    dups = df[df.duplicated(keep=False)]
    if not dups.empty:
        with st.expander(f"👯 Ver filas duplicadas ({fmt(df.duplicated().sum())} sobrantes)"):
            try:
                dups = dups.sort_values(list(dups.columns), na_position="last")
            except TypeError:
                pass
            st.dataframe(dups.head(50), width="stretch")

    e1, e2 = st.columns(2)
    with e1:
        st.markdown("#### Estadísticas de columnas numéricas")
        st.dataframe(diagnostico.resumen_numerico(df), width="stretch", hide_index=True)
    with e2:
        st.markdown("#### Columnas categóricas")
        st.dataframe(diagnostico.resumen_categoricas(df), width="stretch", hide_index=True)

# ============================================================================
# 3. LIMPIEZA
# ============================================================================
OPERACIONES = {
    "🧱 Filas y columnas": [
        "Eliminar filas duplicadas",
        "Eliminar columnas",
        "Eliminar columnas con muchos nulos",
        "Renombrar una columna",
        "Limpiar nombres de columnas",
    ],
    "🕳️ Nulos": ["Tratar valores nulos", "Convertir marcadores (N/A, ?, -) en nulos"],
    "🔤 Texto": ["Unificar variantes (mayúsculas, tildes, espacios)", "Estandarizar texto", "Reemplazar valores"],
    "🔁 Tipos": ["Convertir tipo de columna"],
    "📏 Rangos y atípicos": ["Rango válido (ej. edad entre 0 y 100)", "Valores atípicos (IQR)"],
    "➕ Nueva columna": ["Operación entre columnas", "Extraer parte de una fecha", "Días entre dos fechas", "Agrupar en rangos"],
}


def formulario_operacion(operacion: str) -> tuple[str, str, list[str]] | None:
    """Dibuja los controles de la operación y devuelve (título, código, columnas afectadas)."""
    columnas = list(df.columns)
    numericas = [c for c in columnas if pd.api.types.is_numeric_dtype(df[c])]
    textos = [c for c in columnas if es_texto(df[c])]
    fechas = [c for c in columnas if pd.api.types.is_datetime64_any_dtype(df[c])]

    if operacion == "Eliminar filas duplicadas":
        st.write(f"Filas idénticas detectadas: **{fmt(df.duplicated().sum())}**")
        subset = multiselect(st, "Comparar solo estas columnas (opcional)", columnas, key="lim_dup",
                                help="Vacío = la fila debe ser idéntica en todas las columnas.")
        if subset:
            st.write(f"Duplicados según esas columnas: **{fmt(df.duplicated(subset=subset).sum())}**")
        return (*limpieza.op_eliminar_duplicados(subset), subset)

    if operacion == "Eliminar columnas":
        cols = multiselect(st, "Columnas a eliminar", columnas, key="lim_drop")
        if not cols:
            return None
        return (*limpieza.op_eliminar_columnas(cols), [])

    if operacion == "Eliminar columnas con muchos nulos":
        umbral = st.slider("Eliminar si el % de nulos es mayor que", 0, 100, 60, 5, key="lim_umbral")
        afectadas = [c for c in columnas if df[c].isna().mean() * 100 > umbral]
        st.write("Se eliminarían: " + (", ".join(f"`{c}`" for c in afectadas) if afectadas else "ninguna"))
        return (*limpieza.op_eliminar_columnas_nulas(umbral), [])

    if operacion == "Renombrar una columna":
        actual = st.selectbox("Columna", columnas, key="lim_ren_col")
        nuevo = st.text_input("Nuevo nombre", key="lim_ren_nuevo")
        if not nuevo:
            return None
        return (*limpieza.op_renombrar(actual, nuevo), [])

    if operacion == "Limpiar nombres de columnas":
        st.write("Ejemplo: `Método de Pago` → `metodo_de_pago`. Facilita escribir código después.")
        return (*limpieza.op_limpiar_nombres(), [])

    if operacion == "Tratar valores nulos":
        con_nulos = [c for c in columnas if df[c].isna().any()]
        if not con_nulos:
            st.success("No hay columnas con nulos. 🎉")
            return None
        cols = multiselect(st, "Columnas", con_nulos, key="lim_nul_cols",
                              format_func=lambda c: f"{c} ({df[c].isna().sum()} nulos)")
        estrategia = st.selectbox("¿Qué hacer con los nulos?", limpieza.ESTRATEGIAS_NULOS, key="lim_nul_estr")
        valor = ""
        if estrategia == "Rellenar con un valor fijo":
            valor = st.text_input("Valor", key="lim_nul_valor")
        st.caption("💡 Media: sensible a atípicos · Mediana: robusta · Moda: para categorías · "
                   "Valor anterior / interpolar: para series de tiempo ordenadas.")
        if not cols:
            return None
        return (*limpieza.op_nulos(df, cols, estrategia, valor), cols)

    if operacion == "Convertir marcadores (N/A, ?, -) en nulos":
        texto = st.text_area("Textos que significan 'sin dato' (separados por |)",
                             " | ".join(m for m in limpieza.MARCADORES_NULO if m), key="lim_marc")
        marcadores = [""] + [m.strip() for m in texto.split("|") if m.strip()]
        return (*limpieza.op_marcadores_nulo(marcadores), textos)

    if operacion == "Unificar variantes (mayúsculas, tildes, espacios)":
        st.write("Ejemplo: `medellin`, ` MEDELLIN `, `Medellín` → `Medellín` (la forma más frecuente).")
        cols = multiselect(st, "Columnas de texto", textos, key="lim_unif",
                              format_func=lambda c: f"{c} ({diagnostico.variantes_texto(df[c])} variantes)")
        if not cols:
            return None
        return (*limpieza.op_unificar_variantes(cols), cols)

    if operacion == "Estandarizar texto":
        cols = multiselect(st, "Columnas de texto", textos, key="lim_std")
        e1, e2, e3 = st.columns(3)
        espacios = e1.checkbox("Quitar espacios sobrantes", True, key="lim_std_esp")
        mayus = e2.selectbox("Mayúsculas", ["Sin cambios", "Minúsculas", "MAYÚSCULAS", "Tipo Título"], key="lim_std_may")
        tildes = e3.checkbox("Quitar tildes (á → a, ñ → n)", False, key="lim_std_til")
        if not cols:
            return None
        return (*limpieza.op_texto(cols, espacios, mayus, tildes), cols)

    if operacion == "Reemplazar valores":
        col = st.selectbox("Columna", columnas, key="lim_rep_col")
        conteo = df[col].value_counts(dropna=True)
        opciones = conteo.index[:300].tolist()
        viejos = multiselect(st, "Valores a reemplazar", opciones, key="lim_rep_viejos",
                                format_func=lambda v: f"{v} ({conteo[v]})")
        a_nulo = st.checkbox("Reemplazar por nulo (vacío)", key="lim_rep_nulo")
        nuevo = None if a_nulo else st.text_input("Nuevo valor", key="lim_rep_nuevo")
        st.caption("💡 Útil para unir sinónimos: `F` y `Femenino`, `B/quilla` y `Barranquilla`.")
        if not viejos or (nuevo is not None and nuevo == ""):
            return None
        if nuevo is not None and pd.api.types.is_numeric_dtype(df[col]):
            try:
                nuevo = float(nuevo.replace(",", "."))
            except ValueError:
                st.warning("La columna es numérica: escribe un número.")
                return None
        return (*limpieza.op_reemplazar(col, viejos, nuevo), [col])

    if operacion == "Convertir tipo de columna":
        col = st.selectbox("Columna", columnas, key="lim_tipo_col",
                           format_func=lambda c: f"{c}  ·  {df[c].dtype}")
        st.write("Ejemplos de valores: " + ", ".join(f"`{v}`" for v in df[col].dropna().astype(str).unique()[:6]))
        destino = st.radio("Convertir a", ["Número", "Fecha", "Texto", "Sí / No"], horizontal=True, key="lim_tipo_dest")
        coma, dia_primero = None, True
        if destino == "Número" and es_texto(df[col]):
            sugerido = "Coma (3,5 · 1.250,75)" if carga.usa_coma_decimal(df[col]) else "Punto (3.5 · 1,250.75)"
            opciones_dec = ["Punto (3.5 · 1,250.75)", "Coma (3,5 · 1.250,75)"]
            dec = st.radio("Separador decimal", opciones_dec, index=opciones_dec.index(sugerido),
                           horizontal=True, key="lim_tipo_dec")
            coma = dec.startswith("Coma")
        if destino == "Fecha":
            dia_primero = st.checkbox("Las fechas con / están como día/mes/año", True, key="lim_tipo_dia")
        return (*limpieza.op_convertir(df, col, destino, coma, dia_primero), [col])

    if operacion == "Rango válido (ej. edad entre 0 y 100)":
        if not numericas:
            st.info("No hay columnas numéricas. Conviértelas primero en 🔁 Tipos.")
            return None
        col = st.selectbox("Columna numérica", numericas, key="lim_rango_col")
        r1, r2 = st.columns(2)
        minimo = r1.number_input("Mínimo válido", value=float(df[col].min()), key="lim_rango_min")
        maximo = r2.number_input("Máximo válido", value=float(df[col].max()), key="lim_rango_max")
        fuera = int((~df[col].between(minimo, maximo) & df[col].notna()).sum())
        st.write(f"Valores fuera del rango: **{fuera}**")
        accion = st.radio("Si un valor está fuera del rango", ["Eliminar la fila", "Convertir en nulo"],
                          horizontal=True, key="lim_rango_acc")
        st.caption("💡 'Convertir en nulo' conserva la fila; luego puedes rellenar el nulo con la mediana.")
        return (*limpieza.op_rango(col, minimo, maximo, accion), [col])

    if operacion == "Valores atípicos (IQR)":
        if not numericas:
            st.info("No hay columnas numéricas.")
            return None
        cols = multiselect(st, "Columnas numéricas", numericas, key="lim_atip_cols")
        factor = st.slider("Factor IQR (1.5 = estándar, 3 = solo extremos)", 1.0, 3.0, 1.5, 0.5, key="lim_atip_fac")
        accion = st.radio("Qué hacer", ["Eliminar la fila", "Recortar al límite", "Convertir en nulo"],
                          horizontal=True, key="lim_atip_acc")
        if not cols:
            return None
        return (*limpieza.op_atipicos(cols, accion, factor), cols)

    if operacion == "Operación entre columnas":
        if not numericas:
            st.info("No hay columnas numéricas.")
            return None
        o1, o2, o3 = st.columns([2, 1, 2])
        a = o1.selectbox("Columna A", numericas, key="lim_op_a")
        operador = o2.selectbox("Operación", list(limpieza.OPERADORES), key="lim_op_op")
        usar_col = o3.toggle("Con otra columna", True, key="lim_op_tog")
        b, constante = None, None
        if usar_col:
            b = o3.selectbox("Columna B", numericas, key="lim_op_b")
        else:
            constante = o3.number_input("Número", value=1.0, key="lim_op_cte")
        nombre = st.text_input("Nombre de la nueva columna", key="lim_op_nombre")
        if not nombre:
            return None
        return (*limpieza.op_columna_operacion(nombre, a, operador, b, constante), [nombre])

    if operacion == "Extraer parte de una fecha":
        if not fechas:
            st.info("No hay columnas de fecha. Conviértelas primero en 🔁 Tipos.")
            return None
        col = st.selectbox("Columna de fecha", fechas, key="lim_fecha_col")
        parte = st.selectbox("Parte", list(limpieza.PARTES_FECHA), key="lim_fecha_parte")
        sufijos = {"Año": "anio", "Mes (número)": "mes", "Año-mes (2025-03)": "periodo",
                   "Día de la semana": "dia_semana", "Hora": "hora"}
        nombre = st.text_input("Nombre de la nueva columna", f"{col}_{sufijos[parte]}",
                               key=f"lim_fecha_nombre_{col}_{parte}")
        return (*limpieza.op_columna_fecha(nombre, col, parte), [nombre])

    if operacion == "Días entre dos fechas":
        if len(fechas) < 2:
            st.info("Se necesitan al menos dos columnas de fecha.")
            return None
        f1, f2 = st.columns(2)
        inicio = f1.selectbox("Fecha inicial", fechas, key="lim_dif_ini")
        fin = f2.selectbox("Fecha final", fechas, index=1, key="lim_dif_fin")
        nombre = st.text_input("Nombre de la nueva columna", "dias_transcurridos", key="lim_dif_nombre")
        return (*limpieza.op_diferencia_fechas(nombre, inicio, fin), [nombre])

    if operacion == "Agrupar en rangos":
        if not numericas:
            st.info("No hay columnas numéricas.")
            return None
        col = st.selectbox("Columna numérica", numericas, key="lim_bin_col")
        grupos = st.slider("Número de rangos", 2, 12, 5, key="lim_bin_n")
        nombre = st.text_input("Nombre de la nueva columna", f"{col}_rango", key=f"lim_bin_nombre_{col}")
        return (*limpieza.op_rangos(nombre, col, grupos), [nombre])
    return None


with tab_limpieza:
    titulo("Limpieza de datos", "Cada acción muestra el código pandas que se ejecuta. Puedes deshacer en cualquier momento.")

    b1, b2, b3, b4 = st.columns([1.4, 1, 1, 2.6])
    if b1.button("⚡ Limpieza automática", type="primary", width="stretch",
                 help="Quita espacios, convierte N/A en nulos, corrige tipos, unifica textos, "
                      "elimina duplicados y columnas casi vacías, y rellena nulos (mediana / moda)."):
        try:
            nuevo, pasos, estados = limpieza.limpieza_automatica(df)
        except Exception as exc:
            st.error(f"La limpieza automática falló: {exc}")
        else:
            if pasos:
                st.session_state.pila.extend(estados)
                st.session_state.df = nuevo
                st.session_state.historial.extend(pasos)
                st.session_state.mensaje = f"⚡ Limpieza automática: {len(pasos)} pasos aplicados"
            else:
                st.session_state.mensaje = "Nada que limpiar automáticamente."
            st.rerun()
    b2.button("↩️ Deshacer", on_click=deshacer, disabled=not historial, width="stretch")
    b3.button("🔄 Reiniciar", on_click=reiniciar, disabled=not historial, width="stretch")
    b4.caption("La limpieza automática **no** toca valores atípicos ni rangos imposibles "
               "(ej. edad = 999): eso requiere tu criterio. Revisa la pestaña 🩺 Diagnóstico.")

    izq, der = st.columns([1.35, 1])
    with izq:
        with st.container(border=True):
            categoria = st.radio("Tipo de operación", list(OPERACIONES), horizontal=True, key="op_categoria")
            operacion = st.selectbox("Operación", OPERACIONES[categoria], key="op_operacion")
            try:
                resultado = formulario_operacion(operacion)
            except ValueError as exc:
                st.warning(str(exc))
                resultado = None

            if resultado:
                titulo_op, codigo_op, afectadas = resultado
                st.markdown("**Código pandas que se ejecutará:**")
                st.code(codigo_op, language="python")
                try:
                    previo, paso_previo = limpieza.ejecutar(df, titulo_op, codigo_op)
                    st.caption(f"Vista previa del efecto: {paso_previo.resumen()}")
                    visibles = [c for c in afectadas if c in previo.columns][:3]
                    if visibles:
                        with st.expander("👀 Comparar antes y después"):
                            for col in visibles:
                                if col in df.columns and previo[col].nunique() <= 40 and df[col].nunique() <= 60:
                                    a, d = st.columns(2)
                                    a.markdown(f"**Antes · {col}**")
                                    a.dataframe(df[col].value_counts(dropna=False).rename("registros"), width="stretch")
                                    d.markdown(f"**Después · {col}**")
                                    d.dataframe(previo[col].value_counts(dropna=False).rename("registros"), width="stretch")
                                else:
                                    antes = df[col].head(8).reset_index(drop=True) if col in df.columns else pd.Series(dtype=object)
                                    st.dataframe(pd.DataFrame({f"{col} (antes)": antes,
                                                               f"{col} (después)": previo[col].head(8).reset_index(drop=True)}),
                                                 width="stretch", hide_index=True)
                except Exception as exc:
                    st.error(f"Este código produciría un error: {exc}")
                else:
                    if st.button("✅ Aplicar", type="primary", key="btn_aplicar"):
                        aplicar(titulo_op, codigo_op)

    with der:
        st.markdown(f"#### 📜 Historial ({len(historial)} pasos)")
        if not historial:
            st.caption("Aún no has aplicado ninguna limpieza.")
        for i, paso in enumerate(historial, start=1):
            with st.expander(f"{i}. {paso.titulo}"):
                st.caption(paso.resumen())
                st.code(paso.codigo, language="python")
        if historial:
            script = limpieza.script_completo(info.codigo(), historial)
            st.download_button("⬇️ Descargar script de limpieza (.py)", script, "limpieza.py",
                               "text/x-python", width="stretch")

# ============================================================================
# 4. EXPLORAR
# ============================================================================
categorias = [c for c in df.columns if detectar_tipo(df[c]) in (CATEGORICA, BOOLEANA)
              or (pd.api.types.is_numeric_dtype(df[c]) and 1 < df[c].nunique() <= 15)]
numericas_all = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])
                 and detectar_tipo(df[c]) not in (IDENTIFICADOR, carga.VACIA)]
fechas_all = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
# Para colorear se usan máximo 8 categorías (más colores ya no se distinguen)
categorias_color = [c for c in categorias if df[c].nunique() <= 8]

with tab_explorar:
    titulo("Explorar los datos", f"Trabajas sobre **{fmt(len(filtrado))}** registros (con los filtros de la barra lateral).")
    sub_tabla, sub_agrupar, sub_conteo, sub_stats = st.tabs(
        ["🧾 Tabla", "🧮 Agrupar (tabla dinámica)", "🔢 Conteo de valores", "📐 Estadísticas"])

    with sub_tabla:
        t1, t2, t3 = st.columns([3, 1.4, 1])
        visibles = multiselect(t1, "Columnas visibles", list(df.columns), default=list(df.columns[:12]), key="exp_cols")
        orden = t2.selectbox("Ordenar por", ["(sin orden)"] + list(df.columns), key="exp_orden")
        asc = t3.radio("Sentido", ["↑ Asc", "↓ Desc"], key="exp_asc")
        buscar = st.text_input("🔍 Buscar texto en todas las columnas", key="exp_buscar")
        tabla = filtrado
        if buscar:
            mascara = tabla.astype(str).apply(lambda s: s.str.contains(buscar, case=False, na=False, regex=False)).any(axis=1)
            tabla = tabla[mascara]
        if orden != "(sin orden)":
            tabla = tabla.sort_values(orden, ascending=asc.startswith("↑"))
        st.dataframe(tabla[visibles] if visibles else tabla, width="stretch", height=460)
        st.caption(f"{fmt(len(tabla))} filas")

    with sub_agrupar:
        g1, g2, g3 = st.columns(3)
        por = multiselect(g1, "Agrupar por", list(df.columns), default=categorias[:1], key="exp_gpor")
        valor = g2.selectbox("Valor", [CONTEO] + numericas_all, key="exp_gval")
        funciones = multiselect(g3, "Cálculos", list(AGREGACIONES) + ["Conteo"], default=["Suma", "Promedio"],
                                   key="exp_gfun", disabled=valor == CONTEO)
        if por:
            lista = ", ".join(graficos.q(c) for c in por)
            if valor == CONTEO:
                codigo = f"resultado = df.groupby([{lista}]).size().reset_index(name='registros').sort_values('registros', ascending=False)"
            elif funciones:
                mapa = {"Conteo": "count", **AGREGACIONES}
                aggs = ", ".join(repr(mapa[f]) for f in funciones)
                codigo = f"resultado = df.groupby([{lista}])[{graficos.q(valor)}].agg([{aggs}]).reset_index()"
            else:
                codigo = ""
            if codigo:
                entorno = {"df": filtrado, "pd": pd}
                exec(codigo, entorno)
                resultado = entorno["resultado"]
                st.code(codigo.replace("resultado = ", "resultado = \\\n    "), language="python")
                st.dataframe(resultado.round(2), width="stretch", hide_index=True)
                if len(por) == 1 and len(resultado) <= 40:
                    ycol = resultado.columns[1]
                    fig = px.bar(resultado.sort_values(ycol, ascending=False), x=por[0], y=ycol,
                                 title=f"{ycol} por {por[0]}")
                    grafico(fig, "exp_g_fig", alto=360)
        else:
            st.info("Elige al menos una columna para agrupar.")

    with sub_conteo:
        col_c = st.selectbox("Columna", list(df.columns), key="exp_conteo",
                             index=list(df.columns).index(categorias[0]) if categorias else 0)
        conteo = filtrado[col_c].value_counts(dropna=False).rename_axis(col_c).reset_index(name="registros")
        conteo["%"] = (conteo["registros"] / conteo["registros"].sum() * 100).round(1)
        k1, k2 = st.columns([1, 1.5])
        k1.dataframe(conteo, width="stretch", hide_index=True, height=420)
        top = conteo.head(20).copy()
        top[col_c] = top[col_c].astype(str)
        fig = px.bar(top.sort_values("registros"), x="registros", y=col_c, orientation="h",
                     title=f"Valores más frecuentes de {col_c}", text="registros")
        with k2:
            grafico(fig, "exp_conteo_fig", alto=max(320, 26 * len(top) + 120))

    with sub_stats:
        st.dataframe(diagnostico.resumen_numerico(filtrado), width="stretch", hide_index=True)
        no_num = filtrado.select_dtypes(exclude="number")
        if not no_num.empty:
            st.dataframe(no_num.describe(include="all").T, width="stretch")

# ============================================================================
# 5. DASHBOARD
# ============================================================================
OPS_KPI = {"Suma": "sum", "Promedio": "mean", "Mediana": "median", "Máximo": "max", "Mínimo": "min",
           "Valores únicos": "nunique"}

with tab_dash:
    titulo("Dashboard", "Indicadores y gráficos que se adaptan a las columnas de tu archivo. Todo responde a los filtros.")
    if filtrado.empty:
        st.warning("No hay registros con los filtros actuales.")
    else:
        with st.expander("⚙️ Configurar indicadores (KPI)"):
            config = []
            cols_cfg = st.columns(4)
            candidatas = numericas_all + [c for c in df.columns if c not in numericas_all]
            for i in range(4):
                with cols_cfg[i]:
                    defecto_col = numericas_all[i - 1] if 0 < i <= len(numericas_all) else None
                    col_k = st.selectbox(f"KPI {i + 1}", [CONTEO] + candidatas, key=f"kpi_col_{i}",
                                         index=0 if defecto_col is None else candidatas.index(defecto_col) + 1)
                    es_num = col_k in numericas_all
                    ops = list(OPS_KPI) if es_num else ["Valores únicos"]
                    op_k = st.selectbox("Cálculo", ops, key=f"kpi_op_{i}_{es_num}",
                                        index=0 if i % 2 else min(1, len(ops) - 1), disabled=col_k == CONTEO)
                    config.append((col_k, op_k))
        kp = st.columns(4)
        for i, (col_k, op_k) in enumerate(config):
            if col_k == CONTEO:
                kp[i].metric("Registros", fmt(len(filtrado)))
            else:
                v = filtrado[col_k].agg(OPS_KPI[op_k])
                dec = 2 if op_k in ("Promedio", "Mediana") or (isinstance(v, float) and abs(v) < 100 and v % 1) else 0
                kp[i].metric(f"{op_k} de {col_k}", fmt(float(v), dec))

        # --- Evolución temporal
        if fechas_all:
            st.markdown("#### 📈 Evolución en el tiempo")
            e1, e2, e3, e4, e5 = st.columns(5)
            col_f = e1.selectbox("Fecha", fechas_all, key="dash_f")
            met = e2.selectbox("Medida", [CONTEO] + numericas_all, key="dash_f_met")
            agg = e3.selectbox("Cálculo", list(AGREGACIONES), key="dash_f_agg", disabled=met == CONTEO)
            freq = e4.selectbox("Agrupar por", list(FRECUENCIAS)[1:], index=3, key="dash_f_freq")
            col_color = e5.selectbox("Separar por", ["(ninguno)"] + categorias_color, key="dash_f_color")
            codigo = graficos.codigo_grafico(filtrado, "Líneas", col_f, met,
                                             None if col_color == "(ninguno)" else col_color, agg, freq,
                                             titulo=f"{'Registros' if met == CONTEO else agg + ' de ' + met} por {freq.lower()}")
            grafico(graficos.ejecutar_grafico(filtrado, codigo), "dash_tiempo")

        # --- Categorías
        if categorias:
            st.markdown("#### 🏷️ Comparar categorías")
            c1, c2, c3, c4 = st.columns(4)
            col_cat = c1.selectbox("Categoría", categorias, key="dash_cat")
            met_c = c2.selectbox("Medida", [CONTEO] + numericas_all, key="dash_cat_met")
            agg_c = c3.selectbox("Cálculo", list(AGREGACIONES), key="dash_cat_agg", disabled=met_c == CONTEO)
            top_n = c4.slider("Mostrar top", 3, 25, 10, key="dash_cat_top")
            nombre_med = "Registros" if met_c == CONTEO else f"{agg_c} de {met_c}"
            g1, g2 = st.columns([1.5, 1])
            with g1:
                cod_b = graficos.codigo_grafico(filtrado, "Barras", col_cat, met_c, None, agg_c, top_n=top_n,
                                                horizontal=True, titulo=f"{nombre_med} por {col_cat}")
                grafico(graficos.ejecutar_grafico(filtrado, cod_b), "dash_barras",
                        alto=max(360, 30 * min(top_n, filtrado[col_cat].nunique()) + 120))
            with g2:
                cod_p = graficos.codigo_grafico(filtrado, "Torta / Dona", col_cat, met_c, None, agg_c, top_n=6,
                                                titulo=f"Participación por {col_cat}")
                grafico(graficos.ejecutar_grafico(filtrado, cod_p), "dash_dona")

        # --- Distribución
        if numericas_all:
            st.markdown("#### 📊 Distribución de una variable numérica")
            d1, d2, d3 = st.columns(3)
            col_n = d1.selectbox("Variable", numericas_all, key="dash_num")
            col_sep = d2.selectbox("Comparar por", ["(ninguno)"] + categorias_color, key="dash_num_sep")
            nb = d3.slider("Barras del histograma", 5, 80, 30, key="dash_nbins")
            sep_c = None if col_sep == "(ninguno)" else col_sep
            h1, h2 = st.columns([1.4, 1])
            with h1:
                cod_h = graficos.codigo_grafico(filtrado, "Histograma", col_n, color=sep_c, nbins=nb,
                                                titulo=f"Histograma de {col_n}")
                grafico(graficos.ejecutar_grafico(filtrado, cod_h), "dash_hist")
            with h2:
                cod_c = graficos.codigo_grafico(filtrado, "Caja (boxplot)", sep_c, col_n, sep_c,
                                                titulo=f"Caja de {col_n}")
                grafico(graficos.ejecutar_grafico(filtrado, cod_c), "dash_caja")

        # --- Relaciones
        if len(numericas_all) >= 2:
            st.markdown("#### 🔗 Relación entre variables")
            r1, r2 = st.columns([1, 1])
            with r1:
                s1, s2, s3 = st.columns(3)
                xs = s1.selectbox("Eje X", numericas_all, key="dash_sx")
                ys = s2.selectbox("Eje Y", numericas_all, index=1, key="dash_sy")
                cs = s3.selectbox("Color", ["(ninguno)"] + categorias_color, key="dash_sc")
                muestra = filtrado.sample(5000, random_state=0) if len(filtrado) > 5000 else filtrado
                cod_s = graficos.codigo_grafico(muestra, "Dispersión", xs, ys, None if cs == "(ninguno)" else cs,
                                                titulo=f"{ys} vs {xs}")
                grafico(graficos.ejecutar_grafico(muestra, cod_s), "dash_disp", alto=460)
            with r2:
                corr = filtrado[numericas_all].corr(numeric_only=True).round(2)
                fig = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, aspect="auto",
                                color_continuous_scale=graficos.DIVERGENTE,
                                title="Correlación entre variables numéricas")
                grafico(fig, "dash_corr", alto=520)
                st.caption("Cerca de 1: suben juntas · cerca de −1: una sube y la otra baja · cerca de 0: sin relación lineal.")

# ============================================================================
# 6. CONSTRUCTOR DE GRÁFICOS
# ============================================================================
AYUDA_TIPOS = {
    "Barras": "Comparar una medida entre categorías.",
    "Líneas": "Ver cómo cambia una medida en el tiempo.",
    "Área": "Como líneas, resaltando el volumen acumulado.",
    "Dispersión": "Ver la relación entre dos variables numéricas.",
    "Histograma": "Ver cómo se distribuyen los valores de una variable.",
    "Caja (boxplot)": "Comparar distribuciones y detectar atípicos.",
    "Violín": "Como la caja, mostrando la forma de la distribución.",
    "Torta / Dona": "Ver la participación de cada categoría en el total (pocas categorías).",
    "Mapa de calor": "Cruzar dos categorías (tabla dinámica con colores).",
    "Treemap": "Ver jerarquías: categoría → subcategoría.",
}

with tab_constructor:
    titulo("Constructor de gráficos", "Elige el tipo de gráfico y las columnas. Debajo verás el código Python para reproducirlo en Colab.")
    if filtrado.empty:
        st.warning("No hay registros con los filtros actuales.")
    else:
        todas = list(df.columns)
        izq, der = st.columns([1, 2.6])
        with izq:
            with st.container(border=True):
                tipo = st.selectbox("Tipo de gráfico", graficos.TIPOS_GRAFICO, key="cg_tipo")
                st.caption(AYUDA_TIPOS[tipo])
                ninguno = "(ninguno)"
                x = y = color = None
                agg, freq, top, horiz, nb = "Suma", "Sin agrupar", None, False, 30
                if tipo in ("Barras", "Líneas", "Área"):
                    defecto_x = fechas_all[0] if tipo != "Barras" and fechas_all else (categorias[0] if categorias else todas[0])
                    x = st.selectbox("Eje X", todas, index=todas.index(defecto_x), key="cg_x")
                    y = st.selectbox("Medida (eje Y)", [CONTEO] + numericas_all, key="cg_y")
                    agg = st.selectbox("Cálculo", list(AGREGACIONES), key="cg_agg", disabled=y == CONTEO)
                    if x in fechas_all:
                        freq = st.selectbox("Agrupar fechas por", list(FRECUENCIAS), index=4, key="cg_freq")
                    elif x not in numericas_all:
                        top = st.slider("Top categorías", 3, 50, 15, key="cg_top")
                    c = st.selectbox("Color / separar por", [ninguno] + categorias_color, key="cg_color")
                    color = None if c == ninguno else c
                    if tipo == "Barras":
                        horiz = st.toggle("Barras horizontales", key="cg_h")
                elif tipo == "Dispersión":
                    if len(numericas_all) < 2:
                        st.info("Se necesitan dos columnas numéricas.")
                    else:
                        x = st.selectbox("Eje X", numericas_all, key="cg_x")
                        y = st.selectbox("Eje Y", numericas_all, index=1, key="cg_y")
                        c = st.selectbox("Color", [ninguno] + categorias_color + numericas_all, key="cg_color")
                        color = None if c == ninguno else c
                elif tipo == "Histograma":
                    x = st.selectbox("Variable numérica", numericas_all, key="cg_x") if numericas_all else None
                    nb = st.slider("Número de barras", 5, 100, 30, key="cg_nb")
                    c = st.selectbox("Separar por", [ninguno] + categorias_color, key="cg_color")
                    color = None if c == ninguno else c
                elif tipo in ("Caja (boxplot)", "Violín"):
                    y = st.selectbox("Variable numérica", numericas_all, key="cg_y") if numericas_all else None
                    cx = st.selectbox("Agrupar por (eje X)", [ninguno] + categorias, key="cg_x")
                    x = None if cx == ninguno else cx
                    c = st.selectbox("Color", [ninguno] + categorias_color, key="cg_color")
                    color = None if c == ninguno else c
                elif tipo == "Torta / Dona":
                    x = st.selectbox("Categoría", categorias or todas, key="cg_x")
                    y = st.selectbox("Medida", [CONTEO] + numericas_all, key="cg_y")
                    agg = st.selectbox("Cálculo", list(AGREGACIONES), key="cg_agg", disabled=y == CONTEO)
                    top = st.slider("Máximo de porciones (el resto = Otros)", 2, 12, 6, key="cg_top")
                elif tipo == "Mapa de calor":
                    x = st.selectbox("Columnas (eje X)", categorias or todas, key="cg_x")
                    opciones_f = [c for c in (categorias or todas) if c != x] or todas
                    color = st.selectbox("Filas (eje Y)", opciones_f, key="cg_color")
                    y = st.selectbox("Valor", [CONTEO] + numericas_all, key="cg_y")
                    agg = st.selectbox("Cálculo", list(AGREGACIONES), key="cg_agg", disabled=y == CONTEO)
                elif tipo == "Treemap":
                    x = st.selectbox("Categoría principal", categorias or todas, key="cg_x")
                    c = st.selectbox("Subcategoría", [ninguno] + [k for k in categorias if k != x], key="cg_color")
                    color = None if c == ninguno else c
                    y = st.selectbox("Tamaño según", [CONTEO] + numericas_all, key="cg_y")
                    agg = st.selectbox("Cálculo", list(AGREGACIONES), key="cg_agg", disabled=y == CONTEO)
                titulo_g = st.text_input("Título del gráfico", key="cg_titulo")
        with der:
            try:
                codigo = graficos.codigo_grafico(filtrado, tipo, x, y, color, agg, freq, top, horiz, nb, titulo_g)
                fig = graficos.ejecutar_grafico(filtrado, codigo)
                fig = grafico(fig, "cg_fig", alto=540)
                with st.expander("🐍 Ver el código Python de este gráfico", expanded=False):
                    st.code("import plotly.express as px\n\n" + codigo + "\nfig.show()", language="python")
                html = fig.to_html(include_plotlyjs="cdn").encode("utf-8")
                st.download_button("⬇️ Descargar gráfico interactivo (.html)", html, "grafico.html", "text/html")
            except ValueError as exc:
                st.info(str(exc))
            except Exception as exc:
                st.error(f"No se pudo dibujar el gráfico con esas columnas: {exc}")

# ============================================================================
# 7. EXPORTAR
# ============================================================================
with tab_export:
    titulo("Exportar resultados", "Descarga los datos limpios, los filtrados, el script de Python y un reporte de calidad.")
    base = Path(info.nombre).stem
    x1, x2, x3, x4 = st.columns(4)
    x1.download_button("📄 Datos limpios (.csv)", df.to_csv(index=False).encode("utf-8-sig"),
                       f"{base}_limpio.csv", "text/csv", width="stretch")
    x2.download_button("🔎 Datos filtrados (.csv)", filtrado.to_csv(index=False).encode("utf-8-sig"),
                       f"{base}_filtrado.csv", "text/csv", width="stretch")
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="datos_limpios", index=False)
        nulos_antes = diagnostico.resumen_nulos(original).rename(columns={"nulos": "nulos antes", "% nulos": "% antes"})
        nulos_despues = diagnostico.resumen_nulos(df).rename(columns={"nulos": "nulos después", "% nulos": "% después"})
        nulos_antes.merge(nulos_despues, on="columna", how="outer").to_excel(writer, sheet_name="calidad", index=False)
        pd.DataFrame([{"paso": i, "operación": p.titulo, "efecto": p.resumen(), "código": p.codigo}
                      for i, p in enumerate(historial, 1)]).to_excel(writer, sheet_name="pasos", index=False)
    x3.download_button("📊 Excel con reporte", buffer.getvalue(), f"{base}_reporte.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
    script = limpieza.script_completo(info.codigo(), historial)
    x4.download_button("🐍 Script de limpieza (.py)", script, f"limpieza_{base}.py", "text/x-python", width="stretch")

    st.markdown("#### 📑 Reporte PDF del análisis exploratorio")
    with st.container(border=True):
        st.caption("Incluye resumen, tipos de columna, hallazgos de calidad, estadísticas, gráficos "
                   "de distribución, categorías, correlación, evolución en el tiempo y los pasos de limpieza.")
        p1, p2, p3 = st.columns(3)
        base_pdf = p1.radio("Datos del reporte", ["Datos limpios completos", "Datos filtrados"], key="pdf_base",
                            disabled=len(filtrado) == len(df))
        con_graficos = p2.checkbox("Incluir gráficos", True, key="pdf_graf")
        con_codigo = p3.checkbox("Incluir código de la limpieza", True, key="pdf_cod")
        firma_pdf = (st.session_state.fuente_id, len(historial), df.shape, len(filtrado), base_pdf,
                     con_graficos, con_codigo)
        if st.button("📑 Generar reporte PDF", type="primary"):
            usar_filtro = base_pdf == "Datos filtrados" and len(filtrado) != len(df)
            lectura = ("Excel" if info.es_excel else
                       f"Separador: {carga.NOMBRES_SEPARADOR.get(info.separador, info.separador)} · "
                       f"codificación: {info.codificacion}")
            with st.spinner("Creando el PDF…"):
                try:
                    st.session_state.pdf_firma = firma_pdf
                    st.session_state.pdf = reporte_pdf.generar_pdf(
                        original, filtrado if usar_filtro else df, historial, info.nombre, lectura,
                        con_graficos, con_codigo,
                        nota_filtros=(f"Análisis sobre {fmt(len(filtrado))} registros filtrados "
                                      f"de {fmt(len(df))}." if usar_filtro else ""),
                    )
                except Exception as exc:
                    st.error(f"No se pudo generar el PDF: {exc}")
        if st.session_state.get("pdf") and st.session_state.get("pdf_firma") == firma_pdf:
            st.download_button("⬇️ Descargar reporte PDF", st.session_state.pdf, f"reporte_eda_{base}.pdf",
                               "application/pdf", width="stretch")

    st.markdown("#### Comparación antes y después")
    k = st.columns(4)
    k[0].metric("Filas", fmt(len(df)), fmt(len(df) - len(original)))
    k[1].metric("Columnas", df.shape[1], df.shape[1] - original.shape[1])
    k[2].metric("Nulos", fmt(df.isna().sum().sum()), fmt(df.isna().sum().sum() - original.isna().sum().sum()),
                delta_color="inverse")
    k[3].metric("Duplicados", fmt(df.duplicated().sum()), fmt(df.duplicated().sum() - original.duplicated().sum()),
                delta_color="inverse")
    st.markdown("#### Script completo")
    st.code(script, language="python")

st.markdown(f"<p class='pie-pagina'>{tema.PIE_DE_PAGINA}</p>", unsafe_allow_html=True)
