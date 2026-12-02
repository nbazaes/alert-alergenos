#!/usr/bin/env python3
"""
Genera la presentación de defensa (Fase 3 - 40%) de AllerScan AI en formato PowerPoint (.pptx).
Estilo corporativo INACAP (rojo institucional, grafito y blanco), sin notas de presentador.
Alineada con los criterios 3.1.1, 3.1.2, 3.1.3 y 3.1.4 de Evaluación 4V.docx (5-7 minutos).
"""

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT_DIR / "docs" / "Presentacion_AllerScan_AI.pptx"

# Paleta corporativa INACAP (Rojo institucional + Grafito + Blanco)
INACAP_RED = RGBColor(0xC8, 0x10, 0x2E)       # Rojo corporativo INACAP
INACAP_RED_DARK = RGBColor(0x99, 0x1B, 0x1B)  # Rojo oscuro de acento
INACAP_RED_SOFT = RGBColor(0xFE, 0xF2, 0xF2)  # Tinte rojo suave para tarjetas/pills
CHARCOAL = RGBColor(0x1E, 0x1E, 0x24)         # Grafito oscuro institucional
GRAY_700 = RGBColor(0x37, 0x41, 0x51)
GRAY_500 = RGBColor(0x6B, 0x72, 0x80)
BG_LIGHT = RGBColor(0xF9, 0xFA, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xE5, 0xE7, 0xEB)

# Colores semánticos del semáforo de seguridad
EMERALD = RGBColor(0x05, 0x96, 0x69)
EMERALD_SOFT = RGBColor(0xEC, 0xFD, 0xF5)
AMBER = RGBColor(0xD9, 0x77, 0x06)
AMBER_SOFT = RGBColor(0xFF, 0xFB, 0xEB)


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, badge: str, title: str, subtitle: str = "") -> None:
    # Franja superior rojo INACAP
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INACAP_RED
    bar.line.fill.background()

    # Pill de criterio / sección
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(0.42), Inches(3.3), Inches(0.36))
    pill.fill.solid()
    pill.fill.fore_color.rgb = INACAP_RED_SOFT
    pill.line.color.rgb = INACAP_RED
    pill.line.width = Pt(0.75)
    tf_p = pill.text_frame
    tf_p.margin_left = Inches(0.12)
    tf_p.margin_top = Inches(0.04)
    p = tf_p.paragraphs[0]
    p.text = badge.upper()
    p.font.name = "Calibri"
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = INACAP_RED

    # Título principal
    tb = slide.shapes.add_textbox(Inches(0.7), Inches(0.85), Inches(11.9), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p_t = tf.paragraphs[0]
    p_t.text = title
    p_t.font.name = "Calibri"
    p_t.font.size = Pt(30)
    p_t.font.bold = True
    p_t.font.color.rgb = CHARCOAL

    if subtitle:
        tb_s = slide.shapes.add_textbox(Inches(0.7), Inches(1.48), Inches(11.9), Inches(0.45))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        p_s = tf_s.paragraphs[0]
        p_s.text = subtitle
        p_s.font.name = "Calibri"
        p_s.font.size = Pt(15)
        p_s.font.color.rgb = GRAY_500


def add_footer(slide, slide_num: int, total: int = 8) -> None:
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(6.95), Inches(11.9), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    tb_left = slide.shapes.add_textbox(Inches(0.7), Inches(7.02), Inches(5.5), Inches(0.32))
    p_l = tb_left.text_frame.paragraphs[0]
    p_l.text = "INACAP  |  Ingeniería en Informática  |  AllerScan AI"
    p_l.font.name = "Calibri"
    p_l.font.size = Pt(10)
    p_l.font.bold = True
    p_l.font.color.rgb = INACAP_RED

    tb_right = slide.shapes.add_textbox(Inches(6.5), Inches(7.02), Inches(6.1), Inches(0.32))
    p_r = tb_right.text_frame.paragraphs[0]
    p_r.text = f"TI2082 Aplicaciones Inteligencia Artificial  |  Diapositiva {slide_num} de {total}"
    p_r.font.name = "Calibri"
    p_r.font.size = Pt(10)
    p_r.font.color.rgb = GRAY_500
    p_r.alignment = PP_ALIGN.RIGHT


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    bullets: list[str],
    accent: RGBColor = INACAP_RED,
    bg_color: RGBColor = WHITE,
    title_size: int = 16,
    body_size: float = 13.5,
) -> None:
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = BORDER
    card.line.width = Pt(1.2)

    strip = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(left + 0.08), Inches(top), Inches(width - 0.16), Inches(0.08)
    )
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.2), Inches(width - 0.44), Inches(height - 0.32))
    tf = tb.text_frame
    tf.word_wrap = True

    p_title = tf.paragraphs[0]
    p_title.text = title
    p_title.font.name = "Calibri"
    p_title.font.size = Pt(title_size)
    p_title.font.bold = True
    p_title.font.color.rgb = CHARCOAL
    p_title.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"•  {b}"
        p.font.name = "Calibri"
        p.font.size = Pt(body_size)
        p.font.color.rgb = GRAY_700
        p.space_after = Pt(6)


def build_presentation() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: PORTADA (INACAP ROJO + GRAFITO)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, CHARCOAL)

    # Franja lateral y acento superior rojo INACAP
    deco = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.42), Inches(7.5))
    deco.fill.solid()
    deco.fill.fore_color.rgb = INACAP_RED
    deco.line.fill.background()

    top_accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(0), Inches(12.913), Inches(0.12))
    top_accent.fill.solid()
    top_accent.fill.fore_color.rgb = INACAP_RED
    top_accent.line.fill.background()

    pill1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(1.05), Inches(5.3), Inches(0.42))
    pill1.fill.solid()
    pill1.fill.fore_color.rgb = INACAP_RED
    pill1.line.fill.background()
    p_pill = pill1.text_frame.paragraphs[0]
    p_pill.text = "INACAP  ·  TI2082 APLICACIONES INTELIGENCIA ARTIFICIAL"
    p_pill.font.name = "Calibri"
    p_pill.font.size = Pt(12)
    p_pill.font.bold = True
    p_pill.font.color.rgb = WHITE
    p_pill.alignment = PP_ALIGN.CENTER

    tb1 = s1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(1.6))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "AllerScan AI"
    p.font.name = "Calibri"
    p.font.size = Pt(56)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf1.add_paragraph()
    p2.text = "Escáner Inteligente de Ingredientes y Alérgenos Ocultos"
    p2.font.name = "Calibri"
    p2.font.size = Pt(24)
    p2.font.color.rgb = RGBColor(0xFC, 0xA5, 0xA5)
    p2.space_before = Pt(8)

    # Semáforo visual decorativo
    badges = [
        ("APTO", EMERALD, 1.0, 1.75),
        ("PRECAUCIÓN TRAZAS", AMBER, 2.95, 2.85),
        ("NO APTO", INACAP_RED, 6.0, 1.85),
        ("GUARDRAIL SANITARIO", GRAY_500, 8.05, 2.85),
    ]
    for label, col, x, w in badges:
        shp = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.0), Inches(w), Inches(0.45))
        shp.fill.solid()
        shp.fill.fore_color.rgb = col
        shp.line.fill.background()
        tp = shp.text_frame.paragraphs[0]
        tp.text = label
        tp.font.name = "Calibri"
        tp.font.size = Pt(12)
        tp.font.bold = True
        tp.font.color.rgb = WHITE
        tp.alignment = PP_ALIGN.CENTER

    tb_meta = s1.shapes.add_textbox(Inches(1.0), Inches(5.15), Inches(11.3), Inches(1.75))
    tf_m = tb_meta.text_frame
    tf_m.word_wrap = True
    meta_lines = [
        "Defensa y Demostración — Fase 3 (Evaluación Sumativa 4)",
        "Integrantes: Hugo Contreras · Martin Romero · Nicolás Bazaes",
        "Docente: Enso Guidotti  |  Área Tecnología Aplicada — Ingeniería en Informática",
        "Noviembre / Diciembre 2026",
    ]
    for idx, line in enumerate(meta_lines):
        pm = tf_m.paragraphs[0] if idx == 0 else tf_m.add_paragraph()
        pm.text = line
        pm.font.name = "Calibri"
        pm.font.size = Pt(16 if idx <= 1 else 13.5)
        pm.font.bold = idx <= 1
        pm.font.color.rgb = WHITE if idx <= 1 else RGBColor(0xD1, 0xD5, 0xDB)
        pm.space_after = Pt(6)

    # =========================================================================
    # SLIDE 2: PROBLEMA E IMPACTO (Criterio 3.1.1)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, BG_LIGHT)
    add_header(
        s2,
        "Criterio 3.1.1 · Problema e Impacto",
        "Leer etiquetas de alimentos es lento, confuso y riesgoso",
        "En Chile ~1% de la población es celíaca y 3%–8% presenta alergias o intolerancias alimentarias (MINSAL / Fundación Convivir).",
    )

    add_card(
        s2,
        0.7,
        2.1,
        5.8,
        2.35,
        "El dolor cotidiano en el supermercado",
        [
            "Tipografía diminuta (4 a 6 pt), bajo contraste y envases curvos con reflejos.",
            "Alérgenos ocultos bajo nombres químicos poco intuitivos:",
            "  • caseinato de sodio / lactosuero → Leche (APLV)",
            "  • albúmina / lisozima (E1105) → Huevo",
            "  • extracto de malta / proteína vegetal hidrolizada → Gluten / Soya",
        ],
        accent=INACAP_RED,
    )

    add_card(
        s2,
        6.8,
        2.1,
        5.8,
        2.35,
        "¿A quién le afecta? (Usuario final)",
        [
            "Usuarios primarios: personas con alergias alimentarias (leche, huevo, maní, frutos secos, soya, pescados, sulfitos), celiaquía o intolerancia a la lactosa.",
            "Usuarios secundarios: padres y cuidadores que compran colaciones escolares, y adultos mayores con dificultad visual.",
        ],
        accent=CHARCOAL,
    )

    kpis = [
        ("90 – 180 s", "por envase revisado manualmente\n(+15 a 30 min por compra)", AMBER, AMBER_SOFT),
        ("$3.000 – $15.000", "CLP perdidos por producto\ndesechado tras error de lectura", INACAP_RED, INACAP_RED_SOFT),
        ("Riesgo clínico", "reacciones alérgicas y urgencias\npor reformulaciones silenciosas", CHARCOAL, WHITE),
    ]
    for idx, (big, desc, col, soft) in enumerate(kpis):
        x = 0.7 + idx * 4.08
        box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(4.75), Inches(3.8), Inches(1.85))
        box.fill.solid()
        box.fill.fore_color.rgb = soft
        box.line.color.rgb = col
        box.line.width = Pt(1.4)

        tb = s2.shapes.add_textbox(Inches(x + 0.2), Inches(4.92), Inches(3.4), Inches(1.5))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = big
        p1.font.name = "Calibri"
        p1.font.size = Pt(28)
        p1.font.bold = True
        p1.font.color.rgb = col
        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.name = "Calibri"
        p2.font.size = Pt(13)
        p2.font.color.rgb = GRAY_700
        p2.space_before = Pt(6)

    add_footer(s2, 2)

    # =========================================================================
    # SLIDE 3: PROPUESTA DE VALOR Y ¿POR QUÉ IA? (Criterios 3.1.1 y 3.1.2)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, BG_LIGHT)
    add_header(
        s3,
        "Criterios 3.1.1 y 3.1.2 · Propuesta de Valor",
        "¿Por qué no basta una BD de códigos de barras ni reglas if/else?",
        "Combinamos visión/NLP controlado con taxonomía local MINSAL para entregar un semáforo seguro en menos de 10 segundos.",
    )

    add_card(
        s3,
        0.7,
        2.1,
        5.8,
        4.55,
        "Por qué fallan enfoques tradicionales",
        [
            "Base de datos por código EAN: los fabricantes cambian recetas o líneas (agregando trazas) manteniendo el mismo código de barras, y muchas marcas locales chilenas no existen en bases públicas.",
            "OCR simple + if/else o Regex: fallan ante curvatura, brillos, tipografía rota y, sobre todo, ante matices semánticos y negaciones:",
            "  • 'Libre de gluten' ≠ 'Contiene gluten'",
            "  • 'Puede contener trazas de leche' ≠ 'Leche entera'",
            "  • 'Almidón modificado de maíz' ≠ trigo",
            "No es un chat genérico: usamos OpenCV, salida JSON estricta, taxonomía local MINSAL y guardrail que bloquea fotos borrosas.",
        ],
        accent=CHARCOAL,
    )

    add_card(
        s3,
        6.8,
        2.1,
        5.8,
        2.45,
        "Nuestra Propuesta de Valor",
        [
            "El usuario configura sus restricciones (14 alérgenos MINSAL) y fotografía los ingredientes.",
            "Recibe un semáforo inmediato: APTO / PRECAUCIÓN TRAZAS / NO APTO.",
            "Explica en lenguaje simple exactamente qué ingrediente directo, derivado oculto o traza activó la alerta.",
        ],
        accent=EMERALD,
        bg_color=EMERALD_SOFT,
    )

    add_card(
        s3,
        6.8,
        4.8,
        5.8,
        1.85,
        "Métricas de éxito comprometidas",
        [
            "Recall en alérgenos ≥ 90% (prioridad sanitaria: minimizar falsos negativos).",
            "Accuracy global del semáforo ≥ 85% sobre 25–30 envases reales.",
            "Tiempo de respuesta < 10 segundos (reduciendo de 90–180 s a < 10 s).",
        ],
        accent=INACAP_RED,
    )

    add_footer(s3, 3)

    # =========================================================================
    # SLIDE 4: ARQUITECTURA DEL PIPELINE CONTROLADO (Criterio 3.1.3)
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, BG_LIGHT)
    add_header(
        s4,
        "Criterio 3.1.3 · Arquitectura Híbrida (Nivel 2)",
        "Pipeline en cascada: IA local primero, Gemini solo como respaldo",
        "Stack: React + Tailwind  |  FastAPI + SQLite (bcrypt)  |  OpenCV + PaddleOCR ONNX + BETO ONNX (U. de Chile) + Fallback Gemini.",
    )

    steps = [
        ("1. Captura Web/Móvil", "React + Tailwind\nFoto directa o archivo\nModal de progreso", CHARCOAL),
        ("2. OpenCV + Guardrail", "Nitidez, brillo y CLAHE\nSi borrosa/oscura:\nBLOQUEA sin adivinar", INACAP_RED),
        ("3. PaddleOCR ONNX", "DBNet + SVTR en CPU\nLee envases curvos,\ncolor y rotación 90°", INACAP_RED_DARK),
        ("4. BETO ONNX", "Transformer español\nFine-tuned 28 clases\n0 llamadas a API", EMERALD),
        ("5. Fallback Gemini", "Solo si confianza\nOCR local < 65%:\nJSON estricto", CHARCOAL),
        ("6. Taxonomía + BD", "14 alérgenos MINSAL\nSemáforo explicable\nSQLite + feedback", INACAP_RED),
    ]

    for i, (st_title, st_body, col) in enumerate(steps):
        x = 0.55 + i * 2.08
        box = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.2), Inches(1.92), Inches(2.15))
        box.fill.solid()
        box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = col
        box.line.width = Pt(2)

        hdr = s4.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(2.2), Inches(1.92), Inches(0.45))
        hdr.fill.solid()
        hdr.fill.fore_color.rgb = col
        hdr.line.fill.background()
        ph = hdr.text_frame.paragraphs[0]
        ph.text = st_title
        ph.font.name = "Calibri"
        ph.font.size = Pt(11.5)
        ph.font.bold = True
        ph.font.color.rgb = WHITE
        ph.alignment = PP_ALIGN.CENTER

        tb = s4.shapes.add_textbox(Inches(x + 0.1), Inches(2.75), Inches(1.72), Inches(1.5))
        tf = tb.text_frame
        tf.word_wrap = True
        pb = tf.paragraphs[0]
        pb.text = st_body
        pb.font.name = "Calibri"
        pb.font.size = Pt(11.5)
        pb.font.color.rgb = GRAY_700
        pb.alignment = PP_ALIGN.CENTER

        if i < len(steps) - 1:
            arr = s4.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.94), Inches(3.15), Inches(0.12), Inches(0.24))
            arr.fill.solid()
            arr.fill.fore_color.rgb = GRAY_500
            arr.line.fill.background()

    add_card(
        s4,
        0.7,
        4.65,
        5.8,
        2.05,
        "Persistencia y Privacidad por Diseño",
        [
            "Cuentas seudonimizadas (solo alias, sin RUT ni nombre real) con hash bcrypt y JWT.",
            "SQLite + SQLAlchemy guarda: perfil, historial, motor usado (local vs fallback), confianza, latencia (ms) y feedback.",
            "Claves API aisladas en .env; en modo local las fotos no salen del servidor.",
        ],
        accent=CHARCOAL,
        body_size=12.5,
    )

    add_card(
        s4,
        6.8,
        4.65,
        5.8,
        2.05,
        "¿Por qué arquitectura híbrida en cascada?",
        [
            "Reduce drásticamente costos y dependencia de APIs externas: PaddleOCR ONNX + BETO ONNX resuelven etiquetas nítidas en CPU (~2–3 s).",
            "Doble capa de seguridad: BETO entiende contexto/negaciones y la taxonomía local MINSAL verifica derivados químicos determinísticamente.",
        ],
        accent=INACAP_RED,
        body_size=12.5,
    )

    add_footer(s4, 4)

    # =========================================================================
    # SLIDE 5: DEMO EN VIVO (Criterios 3.1.2 y 3.1.3)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, BG_LIGHT)
    add_header(
        s5,
        "Criterios 3.1.2 y 3.1.3 · Demostración en Vivo",
        "Flujo real de uso en AllerScan AI",
        "Demostración sin intervención manual en navegador de escritorio / cámara móvil.",
    )

    demo_steps = [
        ("1. Perfil seudonimizado", "Crear alias (sin RUT), activar alergias/intolerancias con código de color y modo estricto en trazas.", CHARCOAL),
        ("2. Envase real → IA 100% local", "Subir foto de ingredientes: modal en vivo de las 4 etapas + semáforo resuelto con paddleocr-onnx + beto-onnx.", INACAP_RED),
        ("3. Guardrail sanitario / Fallback", "Foto borrosa: BLOQUEA sin adivinar. Foto difícil con brillo/curva: escala automáticamente a Gemini fallback.", AMBER),
        ("4. Historial y Feedback MLOps", "Revisar registro persistido en SQLite, usar 'Reportar error' y mostrar la pestaña Métricas.", EMERALD),
    ]
    for i, (t, d, col) in enumerate(demo_steps):
        row = i // 2
        col_i = i % 2
        x = 0.7 + col_i * 6.1
        y = 2.15 + row * 1.95
        add_card(s5, x, y, 5.8, 1.7, t, [d], accent=col, body_size=13.5)

    planb = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(6.12), Inches(11.9), Inches(0.62))
    planb.fill.solid()
    planb.fill.fore_color.rgb = INACAP_RED_SOFT
    planb.line.color.rgb = INACAP_RED
    pb_p = planb.text_frame.paragraphs[0]
    pb_p.text = "Plan B de contingencia (rúbrica Fase 3): video de respaldo (< 2 min) + motor 100% offline (PaddleOCR ONNX + BETO ONNX) si falla internet."
    pb_p.font.name = "Calibri"
    pb_p.font.size = Pt(13)
    pb_p.font.bold = True
    pb_p.font.color.rgb = INACAP_RED_DARK
    pb_p.alignment = PP_ALIGN.CENTER

    add_footer(s5, 5)

    # =========================================================================
    # SLIDE 6: EVALUACIÓN CUANTITATIVA (Criterio 3.1.3)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, BG_LIGHT)
    add_header(
        s6,
        "Criterio 3.1.3 · Evaluación del Modelo",
        "Resultados cuantitativos: BETO v2 (ONNX) y Golden Dataset",
        "BETO entrenado con 2.080 etiquetas (curadas + Open Food Facts Chile) con BCEWithLogitsLoss(pos_weight) + evaluación reproducible.",
    )

    rows, cols = 5, 4
    tbl_shape = s6.shapes.add_table(rows, cols, Inches(0.7), Inches(2.15), Inches(11.9), Inches(2.55))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(3.8)
    tbl.columns[1].width = Inches(2.1)
    tbl.columns[2].width = Inches(3.1)
    tbl.columns[3].width = Inches(2.9)

    headers = ["Métrica evaluada", "Meta Fase 1", "BETO v2 Validación (312 casos)", "Pipeline / Golden Dataset"]
    data = [
        ["Recall en alérgenos (sensibilidad)", "≥ 90%", "97.1% micro / 97.5% macro", "100.0% baseline (25 casos)"],
        ["Accuracy / F1 global", "≥ 85%", "91.8% F1 (87.1% precisión)", "96.0% semáforo (24/25)"],
        ["Tiempo promedio de respuesta", "< 10.0 s", "~0.6–0.9 s inferencia BETO CPU", "~2.0–2.5 s local (0 API)"],
        ["Pruebas automatizadas (pytest)", "100% pass", "8/8 unitarias + cascada + API", "Guardrail + PaddleOCR + BETO"],
    ]

    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = INACAP_RED
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = "Calibri"
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row_vals in enumerate(data, start=1):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else RGBColor(0xF3, 0xF4, 0xF6)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = "Calibri"
            p.font.size = Pt(12.5)
            p.font.bold = c_idx in (0, 2)
            p.font.color.rgb = EMERALD if c_idx == 2 else GRAY_700

    add_card(
        s6,
        0.7,
        4.95,
        11.9,
        1.75,
        "Hallazgo real de entrenamiento e ingeniería (MLOps en acción)",
        [
            "En la primera corrida (4 épocas sin pesos), el desbalance 1:10 en 28 clases hundía las probabilidades (~7.5%). Al aplicar BCEWithLogitsLoss(pos_weight≈9.9x) y 8 épocas en Colab GPU T4, el Recall saltó a 97.1%.",
            "Priorizamos Recall sobre Precisión: un Falso Negativo tiene riesgo clínico; un Falso Positivo solo invita a una revisión rápida.",
        ],
        accent=INACAP_RED,
        body_size=13,
    )

    add_footer(s6, 6)

    # =========================================================================
    # SLIDE 7: CICLO DE VIDA MLOPS Y ROLES TÉCNICOS (Criterio 3.1.4)
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, BG_LIGHT)
    add_header(
        s7,
        "Criterio 3.1.4 · Ciclo de Vida y MLOps",
        "Cómo se entrena, versiona y mantiene AllerScan AI en el tiempo",
        "El modelo no es un archivo estático: destilamos escaneos reales, re-entrenamos BETO en Colab y exportamos ONNX.",
    )

    add_card(
        s7,
        0.7,
        2.1,
        3.8,
        4.55,
        "1. Versionado Auditable",
        [
            "Código, API y scripts ML en Git (SemVer).",
            "Taxonomía MINSAL (taxonomy_version) y prompts (PROMPT_VERSION).",
            "Dataset real versionado (Open Food Facts Chile) + Golden Dataset.",
            "Artefacto BETO ONNX (model.onnx + labels.json con métricas).",
            "Cada escaneo en SQLite guarda motor, versión y confianza.",
        ],
        accent=INACAP_RED,
        body_size=12.5,
    )

    add_card(
        s7,
        4.75,
        2.1,
        3.8,
        4.55,
        "2. Monitoreo y Re-entrenamiento",
        [
            "Monitoreamos: tasa de resolución local vs fallback Gemini, latencia, confianza OCR y reportes (scan_feedback).",
            "Gatillo crítico: ≥ 1 falso negativo confirmado → actualizar taxonomía/dataset y re-entrenar BETO en Colab.",
            "Destilación continua: build_dataset.py incorpora automáticamente los escaneos exitosos de SQLite.",
            "Gatillo UX: tasa de fallback > 30% → ajustar preprocesamiento o re-calibrar umbral OCR.",
        ],
        accent=CHARCOAL,
        body_size=12.5,
    )

    add_card(
        s7,
        8.8,
        2.1,
        3.8,
        4.55,
        "3. Roles Técnicos",
        [
            "Ingeniero ML / IA: fine-tuning de BETO, exportación ONNX, calibración de pos_weight, PaddleOCR y guardrail.",
            "Ingeniero de Datos: cura Open Food Facts Chile, audita scan_feedback y actualiza derivados MINSAL.",
            "Desarrollador Full-Stack: mantiene React/Tailwind, FastAPI, seguridad bcrypt y BD.",
            "DevOps / MLOps: CI/CD (pytest + run_evaluation.py), secretos (.env), artefactos ONNX y alertas.",
        ],
        accent=INACAP_RED_DARK,
        body_size=12.5,
    )

    add_footer(s7, 7)

    # =========================================================================
    # SLIDE 8: RIESGOS, LIMITACIONES Y SUPUESTOS CRÍTICOS (OBLIGATORIA)
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, BG_LIGHT)
    add_header(
        s8,
        "Diapositiva Obligatoria · Riesgos y Supuestos",
        "Riesgos, limitaciones y supuestos críticos",
        "Reconocer los límites del sistema es parte esencial de una solución responsable en salud alimentaria.",
    )

    add_card(
        s8,
        0.7,
        2.1,
        5.8,
        4.55,
        "Riesgos y Limitaciones Encontradas",
        [
            "Calidad de captura real: reflejos metálicos, pliegues o fotos muy borrosas → Mitigación: Guardrail OpenCV (bloquea sin adivinar) + PaddleOCR neuronal con rotación 90°.",
            "Falsos negativos en aditivos nuevos o extranjeros → Mitigación: doble capa (BETO + taxonomía MINSAL) y botón 'Reportar error' que alimenta el re-entrenamiento.",
            "Costos y dependencia de APIs externas (Gemini) → Mitigación implementada: cascada local PaddleOCR ONNX + BETO ONNX en CPU; Gemini solo actúa como fallback.",
            "No reemplaza criterio médico: herramienta de apoyo informativo para el consumidor.",
        ],
        accent=INACAP_RED,
        bg_color=INACAP_RED_SOFT,
        body_size=13,
    )

    add_card(
        s8,
        6.8,
        2.1,
        5.8,
        4.55,
        "Supuestos Críticos y Resguardo",
        [
            "Supuesto normativo: el fabricante declara verazmente los ingredientes y trazas según el Reglamento Sanitario de los Alimentos (MINSAL Chile).",
            "Supuesto de uso: el usuario fotografía la lista completa de ingredientes (cara trasera), no solo el frente comercial del envase.",
            "Resguardo ético y de datos: solo se procesan fotografías de envases comerciales (sin rostros, voz ni datos de terceros) y cuentas seudonimizadas sin RUT.",
            "Próximo paso post-MVP: ampliar golden dataset a 100+ envases, agregar OCR local offline completo y notificaciones de alertas sanitarias MINSAL.",
        ],
        accent=CHARCOAL,
        body_size=13,
    )

    add_footer(s8, 8)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PATH))
    print(f"Presentación generada exitosamente: {OUTPUT_PATH}")
    print(f"Total diapositivas: {len(prs.slides)}")


if __name__ == "__main__":
    build_presentation()
