# ♻️ EcoSort Hub

Clasificación automática de residuos y materiales reciclables en logística inversa mediante **Deep Learning (CNN con transfer learning, MobileNetV2)** e interpretabilidad con **LIME**.

Trabajo final del curso **IAI 540** — Maestría en Inteligencia Artificial, Carver University.

**Repositorio:** [https://github.com/pitsburg8280-cmyk/EcoSort-Hub](https://github.com/pitsburg8280-cmyk/EcoSort-Hub)

---

## Descripción

El modelo clasifica una imagen de residuo en **6 categorías**:
`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`.

Está orientado a un centro de distribución / hub logístico, donde apoya la clasificación de residuos de empaque y devoluciones (logística inversa), mejorando la trazabilidad por material y la pureza de los lotes reciclables.

## Resultados del modelo

Entrenado sobre el dataset **TrashNet** (2.527 imágenes, partición estratificada 70/15/15):

| Métrica | Valor |
|---------|-------|
| Accuracy (prueba) | **84,5 %** |
| F1 macro | **0,835** |
| AUC macro (OvR) | **0,978** |

| Clase | Precision | Recall | F1 |
|-------|-----------|--------|-----|
| cardboard | 0,933 | 0,933 | 0,933 |
| glass | 0,894 | 0,776 | 0,831 |
| metal | 0,740 | 0,871 | 0,800 |
| paper | 0,897 | 0,876 | 0,886 |
| plastic | 0,806 | 0,795 | 0,800 |
| trash | 0,727 | 0,800 | 0,762 |

## Requisitos

- Python 3.11
- GPU NVIDIA con CUDA (opcional; también funciona en CPU)

```bash
pip install torch==2.5.1+cu124 torchvision==0.20.1+cu124 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

## Uso

### 1. Entrenar el modelo

```bash
python entrenar_ecosort.py
```

Genera:
- `ecosort_model.pt` — pesos del modelo entrenado.
- `metricas.json` — reporte de clasificación por clase.
- `figuras/` — distribución de clases, ejemplos, curvas de aprendizaje, matriz de confusión y explicaciones LIME.

### 2. Ejecutar la aplicación

```bash
streamlit run app.py
```

Sube una imagen de un residuo y la app mostrará la predicción, las 3 clases más probables y (opcional) la explicación LIME.

## Dataset

[TrashNet](https://huggingface.co/datasets/garythung/trashnet) (Yang & Thung, 2016): imágenes RGB de objetos individuales sobre fondo claro, en 6 clases. Se usa `dataset-resized.zip` descomprimido en la carpeta `dataset-resized/`.

## Estructura del proyecto

```
├── app.py                  # Aplicación Streamlit (EcoSort Hub)
├── entrenar_ecosort.py     # Entrenamiento + evaluación + LIME (PyTorch)
├── requirements.txt
├── dataset-resized/        # Dataset descomprimido por clases
├── figuras/                # Figuras generadas para el informe
├── ecosort_model.pt        # Modelo entrenado
└── metricas.json           # Métricas por clase
```
