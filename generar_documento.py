# =============================================================================
# EcoSort Hub - Generación del documento final (Word) a partir de la plantilla
# Formato: Times New Roman 11, texto justificado, figuras y referencias APA.
# Ejecutar:  python generar_documento.py
# =============================================================================

import os

import docx
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

BASE = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.join(BASE, "Plantilla - Trabajo final.docx")
FIG = os.path.join(BASE, "figuras")
SALIDA = os.path.join(BASE, "Trabajo final - EcoSort Hub.docx")

FONT = "Times New Roman"
FONT_SIZE = Pt(11)

doc = Document(PLANTILLA)

# ---------------------------------------------------------------------------
# Estilo base: Times New Roman 11
# ---------------------------------------------------------------------------
normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = FONT_SIZE
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.15


def _set_run(run, bold=False, italic=False, size=FONT_SIZE, color=None):
    run.font.name = FONT
    run.font.size = size
    run.font.bold = bold
    run.font.italic = italic
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), FONT)
    rFonts.set(qn("w:hAnsi"), FONT)
    rFonts.set(qn("w:cs"), FONT)


def add_para(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False,
             italic=False, size=FONT_SIZE, space_after=6):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        r = p.add_run(text)
        _set_run(r, bold=bold, italic=italic, size=size)
    return p


def add_heading(text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    _set_run(r, bold=True, size=Pt(13 if level == 1 else 12))
    return p


def add_bullet(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Inches(0.3)
    r = p.add_run("• " + text)
    _set_run(r)
    return p


def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(
        url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), FONT)
    rFonts.set(qn("w:hAnsi"), FONT)
    rPr.append(rFonts)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "0563C1")
    rPr.append(c)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)
    return hyperlink


def add_figure(path, caption, width=5.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(path, width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    r = cap.add_run(caption)
    _set_run(r, italic=True, size=Pt(10))


def _set_table_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


def add_table(headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    _set_table_borders(table)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        _set_run(r, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            _set_run(r)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


# ---------------------------------------------------------------------------
# Limpieza de la plantilla (dejar solo la portada "Trabajo final")
# ---------------------------------------------------------------------------
for p in list(doc.paragraphs):
    if "Texto" in p.text:
        p._element.getparent().remove(p._element)

# ---------------------------------------------------------------------------
# PORTADA
# ---------------------------------------------------------------------------
for p in list(doc.paragraphs):
    if p.text.strip() == "Trabajo final":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name = FONT
            r.font.size = Pt(26)
            r.font.bold = True

add_para("", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
add_para("IAI 540 · Módulo 3: Deep Learning Aplicado",
         align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=Pt(14))
add_para("Carver University", align=WD_ALIGN_PARAGRAPH.CENTER, size=Pt(12))
add_para("Maestría en Inteligencia Artificial",
         align=WD_ALIGN_PARAGRAPH.CENTER, size=Pt(12))
add_para("", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)

p = add_para("EcoSort Hub", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True,
             size=Pt(20), space_after=4)
add_para("Clasificación automática de residuos y materiales reciclables en "
         "logística inversa mediante deep learning (CNN con transfer learning) "
         "e interpretabilidad con LIME",
         align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, size=Pt(12))

add_para("", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
add_para("Estudiante: Alvaro Moreno", align=WD_ALIGN_PARAGRAPH.CENTER,
         size=Pt(12))
add_para("Fecha: 22 de noviembre de 2026", align=WD_ALIGN_PARAGRAPH.CENTER,
         size=Pt(12))

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Repositorio del proyecto: ")
_set_run(r)
add_hyperlink(p, "https://github.com/pitsburg8280-cmyk/EcoSort-Hub.git",
              "https://github.com/pitsburg8280-cmyk/EcoSort-Hub.git")

doc.add_page_break()

# ---------------------------------------------------------------------------
# RESUMEN
# ---------------------------------------------------------------------------
add_heading("Resumen", 1)
add_para("Este trabajo desarrolla EcoSort Hub, un sistema de visión por "
         "computador para clasificar residuos en seis categorías (cartón, "
         "vidrio, metal, papel, plástico y basura general) orientado al proceso "
         "de logística inversa de un centro de distribución. Se implementó "
         "transfer learning con MobileNetV2 sobre el dataset TrashNet, con "
         "aumento de datos, pesos de clase para el desbalance y fine-tuning en "
         "dos fases. El modelo alcanzó 84,5 % de exactitud y 0,835 de F1 macro "
         "en el conjunto de prueba, con un AUC macro (OvR) de 0,978. La "
         "interpretabilidad se abordó con LIME, que permitió verificar que el "
         "modelo se apoya predominantemente en el objeto y no en el fondo, y "
         "detectar patrones de confusión entre clases visualmente similares. Se "
         "analiza el impacto organizacional y estratégico de su adopción en un "
         "hub logístico, así como los riesgos técnicos, éticos y operativos, las "
         "limitaciones y las consideraciones de sostenibilidad.")
add_para("Palabras clave: deep learning, CNN, transfer learning, logística "
         "inversa, LIME, economía circular.", italic=True)

# ---------------------------------------------------------------------------
# 1. DESCRIPCIÓN DEL PROBLEMA
# ---------------------------------------------------------------------------
add_heading("1. Descripción del problema y justificación de la solución", 1)
add_heading("1.1 Contexto", 2)
add_para("Los centros de distribución y las operaciones de retail generan "
         "grandes volúmenes de residuos de empaque (cartón, plástico, film, "
         "papel) y de material devuelto. En Panamá, por su rol como hub "
         "logístico regional, la gestión de estos flujos es un componente "
         "creciente de la eficiencia operativa y del cumplimiento ambiental. La "
         "clasificación se realiza hoy de forma manual, lo que genera cuatro "
         "consecuencias documentadas en la literatura de logística inversa: "
         "(a) costos de mano de obra y tiempos de proceso elevados; "
         "(b) inconsistencia entre operarios, con errores de clasificación; "
         "(c) contaminación cruzada del material reciclable, que reduce su valor "
         "de venta; y (d) baja trazabilidad de los volúmenes por tipo de material "
         "(Rogers & Tibben-Lembke, 1999; Ellen MacArthur Foundation, 2013).")

add_heading("1.2 Problema a resolver", 2)
add_para("Clasificar automáticamente, a partir de una imagen, el tipo de "
         "material de un residuo en una de seis clases. Es un problema de "
         "clasificación multiclase con datos de tipo imagen. La decisión que "
         "apoya el sistema es la asignación del residuo a un flujo de disposición "
         "o de valorización, decisión que hoy depende del criterio individual "
         "del operario.")

add_heading("1.3 Justificación del uso de deep learning", 2)
add_bullet("Las imágenes de residuos presentan alta variabilidad (forma, "
           "iluminación, deformación, suciedad), difícil de capturar con reglas "
           "manuales o descriptores diseñados a mano.")
add_bullet("Las redes neuronales convolucionales (CNN) aprenden jerarquías de "
           "rasgos (bordes, texturas, formas) directamente de los píxeles "
           "(Goodfellow, Bengio, & Courville, 2016).")
add_bullet("El transfer learning permite obtener buen desempeño con un dataset "
           "pequeño (2.527 imágenes en este caso) reutilizando rasgos aprendidos "
           "en ImageNet (Deng et al., 2009). Esta es una restricción documentada "
           "del problema (escaso volumen de datos etiquetados), no una hipótesis.")

add_heading("1.4 Objetivos", 2)
add_para("General: diseñar, entrenar, evaluar e interpretar un modelo CNN para "
         "clasificar residuos en seis clases.")
add_para("Específicos:", bold=True, space_after=2)
add_bullet("Analizar la calidad y el balance del dataset.")
add_bullet("Aplicar preprocesamiento y aumento de datos justificados.")
add_bullet("Implementar MobileNetV2 con fine-tuning y evaluarlo con métricas "
           "por clase.")
add_bullet("Interpretar las predicciones con LIME.")
add_bullet("Evaluar el impacto organizacional, ético y de sostenibilidad.")

# ---------------------------------------------------------------------------
# 2. DATASET Y PREPROCESAMIENTO
# ---------------------------------------------------------------------------
add_heading("2. Análisis del dataset y preprocesamiento", 1)
add_heading("2.1 Origen y estructura", 2)
add_para("Dataset TrashNet (Yang & Thung, 2016), disponible públicamente en "
         "Hugging Face (garythung/trashnet) y Kaggle. Contiene 2.527 imágenes "
         "RGB de objetos individuales sobre fondo claro, en seis clases: "
         "cardboard, glass, metal, paper, plastic y trash.")
add_para("Tabla 1. Distribución de clases del dataset.", bold=True, space_after=2)
add_table(
    ["Clase", "Nº de imágenes", "Porcentaje"],
    [["cardboard", "403", "15,9 %"],
     ["glass", "501", "19,8 %"],
     ["metal", "410", "16,2 %"],
     ["paper", "594", "23,5 %"],
     ["plastic", "482", "19,1 %"],
     ["trash", "137", "5,4 %"],
     ["Total", "2.527", "100 %"]],
)
add_figure(os.path.join(FIG, "01_distribucion_clases.png"),
           "Figura 1. Distribución de clases del dataset.", width=5.0)
add_figure(os.path.join(FIG, "02_ejemplos_clases.png"),
           "Figura 2. Ejemplo de una imagen por clase.", width=6.4)

add_heading("2.2 Calidad de los datos y limitaciones", 2)
add_bullet("Desbalance de clases: la clase «trash» es la minoritaria (5,4 %). "
           "Es un hecho documentado del dataset, no una inferencia. Se mitiga "
           "con pesos de clase (balanced) y partición estratificada.")
add_bullet("Fondo homogéneo y objetos aislados: el dataset es más simple que un "
           "entorno operativo real (múltiples objetos, oclusión, suciedad). Esta "
           "es una limitación observada que implica un riesgo de sobreestimar el "
           "desempeño en producción (brecha de dominio). Conviene distinguir: la "
           "brecha de dominio es una hipótesis interpretativa sobre el desempeño "
           "esperado, mientras que la estructura del dataset (objetos aislados "
           "sobre fondo claro) es una característica documentada.")
add_bullet("Tamaño reducido: riesgo de sobreajuste; se mitiga con aumento de "
           "datos, dropout y early stopping.")
add_bullet("Posibles ambigüedades entre clases (papel vs. cartón, plástico vs. "
           "vidrio translúcido), que se contrastan empíricamente en la matriz de "
           "confusión (sección 4.3).")

add_heading("2.3 Preprocesamiento (cada decisión justificada)", 2)
add_bullet("Redimensionado a 224×224: tamaño de entrada nativo de MobileNetV2.")
add_bullet("Normalización con la media y desviación estándar de ImageNet (escala "
           "a [0,1] y luego estandarización): es la normalización con la que se "
           "preentrenó la red, por lo que preserva la distribución de "
           "activaciones esperada por la base.")
add_bullet("Partición estratificada 70/15/15 (entrenamiento/validación/prueba = "
           "1.768/379/380), semilla 42: preserva la proporción de clases y "
           "garantiza reproducibilidad. El conjunto de prueba solo se usa una "
           "vez, al final.")
add_bullet("Aumento de datos (solo en entrenamiento): volteo horizontal, rotación "
           "y zoom de ±10 %, y contraste de ±10 %. Simula variaciones de posición "
           "e iluminación sin alterar la clase. No se usó volteo vertical ni "
           "transformaciones de color agresivas, porque el color es informativo "
           "para el material.")

# ---------------------------------------------------------------------------
# 3. ARQUITECTURA
# ---------------------------------------------------------------------------
add_heading("3. Diseño y justificación de la arquitectura", 1)
add_heading("3.1 Elección", 2)
add_para("Se eligió MobileNetV2 (Sandler et al., 2018) con pesos de ImageNet "
         "porque:")
add_bullet("Es ligera (~3,4 millones de parámetros): viable para despliegue en "
           "el borde (edge), por ejemplo en cámaras sobre una banda transportadora.")
add_bullet("Usa convoluciones separables en profundidad y bloques residuales "
           "invertidos, con buena relación precisión/costo computacional.")
add_bullet("Se entrena en pocos minutos en una GPU de escritorio (en este "
           "trabajo, una NVIDIA RTX 4060).")

add_heading("3.2 Arquitectura propuesta", 2)
add_para("Entrada (224×224×3) → Aumento de datos → Normalización ImageNet → "
         "MobileNetV2 (sin capa superior) → GlobalAveragePooling2D → "
         "Dropout(0,3) → Dense(6, softmax).")

add_heading("3.3 Decisiones de diseño", 2)
add_bullet("Funciones de activación: ReLU6 en la base (propia de MobileNetV2); "
           "softmax en la salida para obtener probabilidades por clase.")
add_bullet("Función de pérdida: cross-entropy categórica con pesos de clase, "
           "adecuada para clasificación multiclase y para compensar el desbalance.")
add_bullet("Optimizador: Adam. Fase 1: lr = 1e-3 con la base congelada. Fase 2 "
           "(fine-tuning de los últimos bloques de la base): lr = 1e-5, para no "
           "destruir los rasgos preentrenados.")
add_bullet("Regularización: Dropout 0,3, aumento de datos, early stopping "
           "(paciencia 4) y ReduceLROnPlateau.")
add_bullet("Hiperparámetros: batch = 32, épocas máximas = 15 por fase.")

add_heading("3.4 Comparación con alternativas descartadas", 2)
add_bullet("Entrenar una CNN desde cero: se descartó por el tamaño reducido del "
           "dataset, que no justifica el costo computacional ni evita el "
           "sobreajuste.")
add_bullet("Uso de una red más grande (ResNet50, EfficientNet): se descartó por "
           "priorizar el despliegue en el borde y la eficiencia energética, "
           "coherentes con la lógica de sostenibilidad del proyecto.")
add_bullet("Clasificador clásico sobre descriptores (HOG/SIFT + SVM): se "
           "descartó por la alta variabilidad visual de los residuos, que las "
           "CNN capturan mejor de forma automática.")

# ---------------------------------------------------------------------------
# 4. RESULTADOS
# ---------------------------------------------------------------------------
add_heading("4. Resultados del entrenamiento y evaluación", 1)
add_heading("4.1 Entrenamiento", 2)
add_para("La Figura 3 muestra las curvas de exactitud y pérdida, con la línea "
         "punteada que marca el inicio del fine-tuning.")
add_bullet("Fase 1 (base congelada): convergencia cercana a la época 13, con la "
           "mejor exactitud en validación en 86,3 %.")
add_bullet("Fase 2 (fine-tuning): la exactitud en validación sube hasta 88,7 % "
           "(época 10), y el early stopping se activa en la época 13.")
add_bullet("La brecha entre entrenamiento y validación es moderada, lo que "
           "indica un sobreajuste controlado gracias al dropout, el aumento de "
           "datos y la tasa de aprendizaje baja del fine-tuning.")
add_figure(os.path.join(FIG, "03_curvas_entrenamiento.png"),
           "Figura 3. Curvas de accuracy y pérdida (entrenamiento vs. validación).",
           width=6.2)

add_heading("4.2 Desempeño en el conjunto de prueba (n = 380)", 2)
add_para("Tabla 2. Precision, recall y F1 por clase (classification_report).",
         bold=True, space_after=2)
add_table(
    ["Clase", "Precision", "Recall", "F1-score", "Soporte"],
    [["cardboard", "0,933", "0,933", "0,933", "60"],
     ["glass", "0,894", "0,776", "0,831", "76"],
     ["metal", "0,740", "0,871", "0,800", "62"],
     ["paper", "0,897", "0,876", "0,886", "89"],
     ["plastic", "0,806", "0,795", "0,800", "73"],
     ["trash", "0,727", "0,800", "0,762", "20"],
     ["macro avg", "0,833", "0,842", "0,835", "380"]],
)
add_bullet("Accuracy global: 84,5 %")
add_bullet("F1 macro: 0,835")
add_bullet("AUC macro (OvR): 0,978")
add_figure(os.path.join(FIG, "04_matriz_confusion.png"),
           "Figura 4. Matriz de confusión del conjunto de prueba.", width=4.6)

add_heading("4.3 Interpretación de resultados", 2)
add_para("La mejor clase es cardboard (F1 0,933) y paper (F1 0,886), "
         "probablemente por la textura distintiva del cartón corrugado y de la "
         "fibra del papel. La clase con peor F1 es trash (0,762), coherente con "
         "su menor cantidad de ejemplos (20 en prueba) y con su naturaleza "
         "heterogénea: «basura» es una categoría residual, no un material con "
         "rasgos visuales consistentes.")
add_para("La matriz de confusión permite verificar la hipótesis de ambigüedad "
         "entre clases: los mayores errores se concentran entre plástico y vidrio "
         "(objetos translúcidos y brillantes) y, en menor medida, entre papel y "
         "cartón. La clase metal presenta la precision más baja (0,740) pero un "
         "recall alto (0,871), lo que indica que recibe falsos positivos de otras "
         "clases (principalmente vidrio y plástico brillante). Estas son "
         "observaciones empíricas de la matriz, no supuestos previos.")
add_para("Justificación de las métricas: el accuracy puede ocultar mal desempeño "
         "en clases minoritarias, por lo que se prioriza el F1 macro (0,835). En "
         "logística inversa, el recall de los materiales de alto valor (metal, "
         "cartón) importa por el ingreso que se evita perder, y la precision de "
         "las clases reciclables importa por la contaminación del lote. El costo "
         "de los errores es asimétrico: clasificar basura como reciclable "
         "contamina el lote, mientras que clasificar reciclable como basura "
         "implica pérdida de valor.")
add_para("Comparación con línea base: la base congelada alcanzó 86,3 % en "
         "validación, y el fine-tuning la elevó a 88,7 % (mejora de 2,4 puntos), "
         "lo que justifica el costo adicional de la segunda fase. La exactitud en "
         "prueba (84,5 %) es algo menor que la mejor validación, comportamiento "
         "esperado por la variabilidad de la partición.")

# ---------------------------------------------------------------------------
# 5. INTERPRETABILIDAD
# ---------------------------------------------------------------------------
add_heading("5. Interpretabilidad con LIME", 1)
add_heading("5.1 Método", 2)
add_para("LIME (Ribeiro, Singh, & Guestrin, 2016) explica una predicción "
         "individual segmentando la imagen en superpíxeles, perturbándola "
         "(ocultando segmentos) y ajustando un modelo lineal local que mide la "
         "contribución de cada región a la clase predicha. Se usaron 1.000 "
         "muestras por imagen y los 8 superpíxeles más influyentes.")

add_heading("5.2 Resultados", 2)
add_para("Las Figuras 5 a 8 muestran explicaciones de cuatro casos correctamente "
         "clasificados (verde: regiones que apoyan la predicción; rojo: regiones "
         "que la contradicen). Las Figuras 9 a 11 muestran tres casos mal "
         "clasificados.")
for i in range(1, 5):
    add_figure(os.path.join(FIG, f"05_lime_correcto_{i}.png"),
               f"Figura {4 + i}. Explicación LIME de un caso correctamente "
               f"clasificado ({i}).", width=4.4)
for i in range(1, 4):
    add_figure(os.path.join(FIG, f"06_lime_error_{i}.png"),
               f"Figura {8 + i}. Explicación LIME de un caso mal clasificado "
               f"({i}).", width=4.4)

add_para("Análisis:", bold=True, space_after=2)
add_bullet("En los casos correctos, las regiones de mayor peso se ubican sobre el "
           "objeto y no sobre el fondo. Esto es evidencia de que el modelo no "
           "depende del fondo claro, lo que descarta (en estos casos) el efecto "
           "«Clever Hans» en que el modelo aprendería a explotar una pista "
           "espuria del fondo. Esta conclusión se limita a las muestras "
           "inspeccionadas: es una verificación muestral, no una garantía sobre "
           "todo el conjunto.")
add_bullet("Los rasgos que parecen decisivos son la textura corrugada del cartón, "
           "el brillo del metal y la transparencia del vidrio; esta es una "
           "hipótesis interpretativa consistente con los superpíxeles destacados, "
           "no una medición formal de rasgos.")
add_bullet("En los errores, LIME muestra que el modelo se apoya en regiones del "
           "objeto compartidas visualmente con la clase confundida (por ejemplo, "
           "bordes brillantes entre vidrio y plástico), lo que vincula la "
           "explicación local con el patrón observado en la matriz de confusión.")
add_bullet("Limitaciones de LIME: inestabilidad por el muestreo aleatorio, "
           "dependencia de la segmentación y explicaciones únicamente locales "
           "(Molnar, 2022).")
add_bullet("Uso práctico: auditoría del modelo antes del despliegue y generación "
           "de confianza en los operarios.")

# ---------------------------------------------------------------------------
# 6. IMPACTO ORGANIZACIONAL
# ---------------------------------------------------------------------------
add_heading("6. Análisis de impacto organizacional y estratégico", 1)
add_heading("6.1 Organización de referencia (verosímil)", 2)
add_para("Centro de distribución de un operador logístico/retail en el Hub "
         "Logístico de Panamá, que procesa 60 toneladas mensuales de residuos de "
         "empaque y devoluciones, con una estación de clasificación manual "
         "atendida por dos operarios por turno. Las cifras de esta sección son "
         "supuestos ilustrativos declarados explícitamente; no corresponden a "
         "datos medidos de una empresa real.")

add_heading("6.2 Solución propuesta", 2)
add_para("Cámara industrial sobre la cinta o mesa de clasificación + modelo en "
         "un dispositivo edge + panel de control (volumen por material, tasa de "
         "confianza, alertas). Las predicciones con baja confianza se derivan a "
         "revisión humana (human-in-the-loop).")

add_heading("6.3 Impacto en procesos", 2)
add_bullet("Reducción del tiempo de clasificación y estandarización del criterio "
           "entre turnos y operarios.")
add_bullet("Trazabilidad por material, útil para reportes ESG y para negociar "
           "con recicladores.")
add_bullet("Mayor pureza de los lotes y mejor precio de venta del material "
           "reciclado.")

add_heading("6.4 Impacto en las personas", 2)
add_bullet("Reasignación del personal hacia supervisión, control de calidad y "
           "mantenimiento (no reemplazo).")
add_bullet("Necesidad de capacitación y gestión del cambio; riesgo de resistencia "
           "si el sistema se percibe como vigilancia o amenaza laboral.")
add_bullet("LIME contribuye a la confianza: el operario puede ver por qué decidió "
           "el modelo.")

add_heading("6.5 Impacto en la toma de decisiones", 2)
add_para("Datos en tiempo real para dimensionar operaciones, negociar precios "
         "con recicladores y medir indicadores de economía circular.")

add_heading("6.6 Viabilidad de adopción", 2)
add_bullet("Tecnológica: hardware accesible y modelo ligero. Requiere fine-tuning "
           "con imágenes propias de la operación.")
add_bullet("Procesual: integración con el WMS/ERP y definición del umbral de "
           "confianza para la derivación humana.")
add_bullet("Humana: plan de capacitación y comunicación.")

add_para("Tabla 3. Matriz de riesgos.", bold=True, space_after=2)
add_table(
    ["Riesgo", "Probabilidad", "Impacto", "Mitigación"],
    [["Sesgo de dataset / brecha de dominio", "Media", "Alto",
      "Fine-tuning con datos locales y monitoreo de deriva"],
     ["Error que contamina un lote", "Media", "Medio",
      "Umbral de confianza + revisión humana en baja confianza"],
     ["Resistencia laboral del personal", "Media", "Medio",
      "Comunicación, capacitación y reasignación (no reemplazo)"],
     ["Privacidad (captación de personas)", "Baja", "Medio",
      "Enfoque del área de clasificación y minimización de datos"]],
)

add_heading("6.7 Escalabilidad y sostenibilidad", 2)
add_bullet("Piloto en una estación → varias estaciones → red de centros.")
add_bullet("MLOps: monitoreo de deriva de datos, reentrenamiento periódico y "
           "versionado del modelo.")
add_bullet("Costo-beneficio ilustrativo (supuestos explícitos): inversión inicial "
           "de US$ 4.000 (cámara + dispositivo edge + integración); ahorro "
           "estimado de US$ 500/mes por reducción de horas de clasificación "
           "manual y de US$ 300/mes por mayor precio del material limpio; retorno "
           "en ~5 meses. Estos valores son estimaciones con supuestos declarados "
           "y deben validarse en el piloto.")
add_bullet("KPIs: pureza del lote (%), tiempo por unidad, % de predicciones "
           "derivadas a revisión humana y ahorro mensual.")

# ---------------------------------------------------------------------------
# 7. REFLEXIÓN FINAL
# ---------------------------------------------------------------------------
add_heading("7. Reflexión final y análisis crítico", 1)
add_heading("7.1 Resultados técnicos", 2)
add_para("El modelo alcanza 84,5 % de exactitud y 0,835 de F1 macro sobre un "
         "dataset pequeño y desbalanceado, lo que valida la estrategia de "
         "transfer learning con MobileNetV2. El resultado es transferible como "
         "punto de partida, no como solución lista para producción: el desempeño "
         "real dependerá del grado en que las imágenes operativas se parezcan a "
         "las de TrashNet.")

add_heading("7.2 Sesgos y limitaciones", 2)
add_bullet("Sesgo de dataset: fondo uniforme, objetos aislados y origen "
           "geográfico limitado. Puede fallar con empaques propios de la región, "
           "objetos sucios, aplastados o superpuestos (limitación documentada).")
add_bullet("Clases cerradas: el modelo no reconoce materiales fuera de las seis "
           "categorías (multicapa, tetrapak, residuos peligrosos) (limitación "
           "estructural).")
add_bullet("Brecha de dominio entre el dataset y la operación real, y posible "
           "sobreestimación del desempeño en producción (hipótesis interpretativa "
           "sobre el desempeño esperado).")

add_heading("7.3 Implicancias éticas y normativas", 2)
add_bullet("Impacto laboral y transición justa de los trabajadores.")
add_bullet("Privacidad: las cámaras podrían captar personas; se recomienda "
           "enfocar solo el área de clasificación y aplicar minimización de datos "
           "(en Panamá aplica la Ley 81 de 2019 sobre protección de datos "
           "personales; verifica el texto vigente antes de citarlo).")
add_bullet("Transparencia y supervisión humana: el sistema asiste, no decide solo "
           "en casos de baja confianza.")
add_bullet("Responsabilidad ante errores que afecten la seguridad (por ejemplo, "
           "residuos peligrosos mal clasificados).")

add_heading("7.4 Sostenibilidad", 2)
add_bullet("Contribución a la economía circular y a la reducción de residuos en "
           "vertedero (Ellen MacArthur Foundation, 2013).")
add_bullet("Huella computacional: un modelo ligero y el transfer learning reducen "
           "el consumo energético frente a entrenar desde cero, alineado con el "
           "enfoque ambiental del proyecto.")

add_heading("7.5 Postura profesional", 2)
add_para("Adopción gradual con piloto, supervisión humana obligatoria bajo un "
         "umbral de confianza, auditoría periódica con LIME y reentrenamiento con "
         "datos locales antes de escalar. No se recomienda el despliegue "
         "automático sin estas salvaguardas, por el costo asimétrico de los "
         "errores y la brecha de dominio identificada.")

add_heading("7.6 Trabajo futuro", 2)
add_para("Detección de múltiples objetos (YOLO), incorporación de datos propios "
         "del hub, comparación con Vision Transformers y complemento de la "
         "interpretabilidad con SHAP y Grad-CAM.")

# ---------------------------------------------------------------------------
# REFERENCIAS
# ---------------------------------------------------------------------------
add_heading("Referencias (APA 7ª ed.)", 1)

referencias = [
    ("Deng, J., Dong, W., Socher, R., Li, L.-J., Li, K., & Fei-Fei, L. (2009). "
     "ImageNet: A large-scale hierarchical image database. 2009 IEEE Conference "
     "on Computer Vision and Pattern Recognition, 248–255. ",
     "https://doi.org/10.1109/CVPR.2009.5206848"),
    ("Ellen MacArthur Foundation. (2013). Towards the circular economy: Economic "
     "and business rationale for an accelerated transition. ",
     "https://www.ellenmacarthurfoundation.org/towards-the-circular-economy-vol-1-"
     "an-economic-and-business-rationale-for-an"),
    ("Goodfellow, I., Bengio, Y., & Courville, A. (2016). Deep learning. MIT "
     "Press. ", "https://www.deeplearningbook.org/"),
    ("Molnar, C. (2022). Interpretable machine learning: A guide for making black "
     "box models explainable (2.ª ed.). ",
     "https://christophm.github.io/interpretable-ml-book/"),
    ("Ribeiro, M. T., Singh, S., & Guestrin, C. (2016). «Why should I trust "
     "you?»: Explaining the predictions of any classifier. Proceedings of the "
     "22nd ACM SIGKDD International Conference on Knowledge Discovery and Data "
     "Mining, 1135–1144. ", "https://doi.org/10.1145/2939672.2939778"),
    ("Rogers, D. S., & Tibben-Lembke, R. S. (1999). Going backwards: Reverse "
     "logistics trends and practices. Reverse Logistics Executive Council.", None),
    ("Sandler, M., Howard, A., Zhu, M., Zhmoginov, A., & Chen, L.-C. (2018). "
     "MobileNetV2: Inverted residuals and linear bottlenecks. Proceedings of the "
     "IEEE Conference on Computer Vision and Pattern Recognition, 4510–4520. ",
     "https://doi.org/10.1109/CVPR.2018.00474"),
    ("Yang, M., & Thung, G. (2016). Classification of trash for recyclability "
     "status (CS229 Project Report). Stanford University. ",
     "https://github.com/garythung/trashnet"),
]

for texto, url in referencias:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.5)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(texto)
    _set_run(r)
    if url:
        add_hyperlink(p, url, url)

# ---------------------------------------------------------------------------
# ANEXOS
# ---------------------------------------------------------------------------
doc.add_page_break()
add_heading("Anexos", 1)
add_para("Anexo A. Código fuente (entrenar_ecosort.py y app.py), disponible en "
         "el repositorio.", space_after=2)
p = doc.add_paragraph()
r = p.add_run("Anexo B. Enlace al dataset: ")
_set_run(r)
add_hyperlink(p, "https://huggingface.co/datasets/garythung/trashnet",
              "https://huggingface.co/datasets/garythung/trashnet")
add_para("Anexo C. Salida completa del classification_report (metricas.json) y "
         "figuras en la carpeta /figuras.", space_after=2)

doc.save(SALIDA)
print("Documento generado:", SALIDA)
