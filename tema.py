"""
🎨 TEMA VISUAL DEL DASHBOARD
============================
Configuración visual y perfiles seleccionables desde la barra lateral.

Reglas:
  1. Cambia solo lo que está a la DERECHA del signo "=".
  2. Los colores van entre comillas y en formato hexadecimal: "#1d4ed8".
     Busca colores en: https://htmlcolorcodes.com/es/
  3. No borres ningún nombre de la izquierda (la app los necesita).
  4. Guarda el archivo (Ctrl + S) y recarga la página del dashboard.

Si algo se daña, vuelve a copiar este archivo desde GitHub.
"""

# ---------------------------------------------------------------------------
# 1. TEXTOS DE LA APP
# ---------------------------------------------------------------------------
TITULO = "Mi análisis de ventas"
ICONO = "🛒"  # emoji que aparece en el título y en la pestaña del navegador
SUBTITULO = (
    "Carga un archivo, diagnostica su calidad, límpialo paso a paso viendo el código "
    "pandas de cada acción y explóralo con filtros, tablas dinámicas y gráficos interactivos."
)
PIE_DE_PAGINA = "Mi análisis de ventas · Streamlit + pandas + Plotly"

# ---------------------------------------------------------------------------
# 2. TIPOGRAFÍA
# ---------------------------------------------------------------------------
# Nombre de una fuente de Google Fonts (https://fonts.google.com), por ejemplo:
# "Inter", "Poppins", "Roboto", "Montserrat", "Nunito", "Lato"
FUENTE = "Poppins"
TAMANO_TEXTO_GRAFICOS = 14  # tamaño de letra dentro de los gráficos

# ---------------------------------------------------------------------------
# 3. COLORES GENERALES
# ---------------------------------------------------------------------------
# ¿Tema oscuro? Pon True y cambia también los colores de abajo a tonos oscuros
# (fondo y tarjetas oscuros, texto y títulos claros).
MODO_OSCURO = False

COLOR_FONDO = "#F0F7F5"           # fondo de toda la página
COLOR_TARJETAS = "#FFFFFF"        # fondo de métricas, gráficos y barra lateral
COLOR_BORDES = "#CDE5DF"          # líneas alrededor de las tarjetas
COLOR_TEXTO = "#163B35"           # texto normal de toda la app
COLOR_TITULOS = "#123D35"         # títulos de cada sección
COLOR_TEXTO_SECUNDARIO = "#526B66"  # descripciones y textos pequeños
COLOR_PRINCIPAL = "#047857"       # botones, pestaña activa y detalles

# ---------------------------------------------------------------------------
# 4. ENCABEZADO (el banner grande de arriba)
# ---------------------------------------------------------------------------
# Es un degradado de 3 colores: inicio → centro → final
ENCABEZADO_COLOR_1 = "#D1FAE5"
ENCABEZADO_COLOR_2 = "#A7F3D0"
ENCABEZADO_COLOR_3 = "#99F6E4"
ENCABEZADO_COLOR_TEXTO = "#123D35"

# ---------------------------------------------------------------------------
# 5. FORMA
# ---------------------------------------------------------------------------
REDONDEO = 16  # qué tan redondeadas son las esquinas (0 = cuadradas, 30 = muy redondas)
SOMBRAS = True  # True = tarjetas con sombra · False = diseño plano

# ---------------------------------------------------------------------------
# 6. COLORES DE LOS GRÁFICOS
# ---------------------------------------------------------------------------
# Colores para las categorías, en orden (1.ª categoría, 2.ª, 3.ª…).
# Deja al menos 8 colores y procura que se distingan bien entre sí.
PALETA = [
    "#059669",  # Verde esmeralda
    "#0891B2",  # Turquesa
    "#D97706",  # Ámbar
    "#9333EA",  # Violeta
    "#DB2777",  # Rosa
    "#2563EB",  # Azul
    "#DC2626",  # Coral
    "#64748B"   # Gris pizarra
]

# Escala para valores de menor a mayor (del más claro al más oscuro)
SECUENCIAL = ["#ECFDF5", "#A7F3D0", "#6EE7B7", "#34D399", "#10B981", "#047857", "#064E3B"]

# Escala para correlaciones: negativo → cero → positivo
DIVERGENTE = ["#EF4444", "#FCA5A5", "#374151", "#5EEAD4", "#10B981"]


# 7. PERFILES VISUALES
from types import SimpleNamespace

TEMA_PREDETERMINADO = "Claro"
TEMAS = {
    "Claro": {},
    "Oscuro": {
        "MODO_OSCURO": True,
        "COLOR_FONDO": '#0B1120',
        "COLOR_TARJETAS": '#162231',
        "COLOR_BORDES": '#2C4A50',
        "COLOR_TEXTO": '#E2E8F0',
        "COLOR_TITULOS": '#F1F5F9',
        "COLOR_TEXTO_SECUNDARIO": '#94B8B5',
        "COLOR_PRINCIPAL": '#10B981',
        "ENCABEZADO_COLOR_1": '#064E3B',
        "ENCABEZADO_COLOR_2": '#047857',
        "ENCABEZADO_COLOR_3": '#0F766E',
        "ENCABEZADO_COLOR_TEXTO": '#FFFFFF',
    },
    "Cálido": {
        "MODO_OSCURO": False,
        "COLOR_FONDO": '#FFF7ED',
        "COLOR_TARJETAS": '#FFFCF7',
        "COLOR_BORDES": '#EAD5BF',
        "COLOR_TEXTO": '#573C29',
        "COLOR_TITULOS": '#492D1B',
        "COLOR_TEXTO_SECUNDARIO": '#785B46',
        "COLOR_PRINCIPAL": '#C2410C',
        "ENCABEZADO_COLOR_1": '#FFEDD5',
        "ENCABEZADO_COLOR_2": '#FED7AA',
        "ENCABEZADO_COLOR_3": '#FDE68A',
        "ENCABEZADO_COLOR_TEXTO": '#573C29',
    },
}

def obtener_tema(nombre):
    """Devuelve una configuración independiente, sin modificar el módulo global."""
    base = {k: v for k, v in globals().items() if k.isupper() and k not in ("TEMAS", "TEMA_PREDETERMINADO")}
    base.update(TEMAS.get(nombre, TEMAS[TEMA_PREDETERMINADO]))
    return SimpleNamespace(**base)
