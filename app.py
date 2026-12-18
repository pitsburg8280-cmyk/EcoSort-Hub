# =============================================================================
# EcoSort Hub - Aplicación Streamlit
# Clasifica una imagen de residuo en 6 categorías usando el modelo entrenado
# (MobileNetV2 + transfer learning) y muestra una explicación con LIME.
# Ejecutar:  streamlit run app.py
# =============================================================================

import os

import numpy as np
import streamlit as st
import torch
import torch.nn as nn
from PIL import Image
from torchvision import transforms
from torchvision.models import MobileNet_V2_Weights, mobilenet_v2

RUTA_MODELO = "ecosort_model.pt"

st.set_page_config(page_title="EcoSort Hub", page_icon="♻️", layout="wide")
st.title("♻️ EcoSort Hub")
st.caption("Clasificación automática de residuos y materiales reciclables en "
           "logística inversa · MobileNetV2 + LIME")


@st.cache_resource
def cargar_modelo():
    checkpoint = torch.load(RUTA_MODELO, map_location="cpu", weights_only=False)
    clases = checkpoint["classes"]
    modelo = mobilenet_v2(weights=MobileNet_V2_Weights.IMAGENET1K_V1)
    in_features = modelo.classifier[1].in_features
    modelo.classifier = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, len(clases)),
    )
    modelo.load_state_dict(checkpoint["state_dict"])
    modelo.eval()
    return modelo, checkpoint


def preprocesar(imagen, checkpoint):
    tf = transforms.Compose([
        transforms.Resize((checkpoint["img_size"], checkpoint["img_size"])),
        transforms.ToTensor(),
        transforms.Normalize(checkpoint["mean"], checkpoint["std"]),
    ])
    return tf(imagen).unsqueeze(0)


if not os.path.exists(RUTA_MODELO):
    st.warning(f"No se encontró `{RUTA_MODELO}`. Ejecuta primero "
               "`python entrenar_ecosort.py` para entrenar el modelo.")
    st.stop()

modelo, checkpoint = cargar_modelo()
clases = checkpoint["classes"]

subida = st.file_uploader("Sube una imagen de un residuo", type=["jpg", "jpeg", "png"])

if subida is not None:
    imagen = Image.open(subida).convert("RGB")
    col1, col2 = st.columns(2)
    col1.image(imagen, caption="Imagen subida", use_container_width=True)

    x = preprocesar(imagen, checkpoint)
    with torch.no_grad():
        probs = torch.softmax(modelo(x), dim=1)[0].numpy()

    pred = int(probs.argmax())
    conf = float(probs[pred])

    col2.markdown(f"### Predicción: **{clases[pred].capitalize()}**")
    col2.metric("Confianza", f"{conf:.1%}")

    # Top-3 con barras
    top3 = np.argsort(probs)[::-1][:3]
    datos = {clases[i].capitalize(): float(probs[i]) for i in top3}
    col2.subheader("Top 3 clases")
    col2.bar_chart(datos)

    # Explicación LIME (opcional)
    if st.checkbox("Mostrar explicación con LIME", value=False):
        from lime import lime_image
        from skimage.segmentation import mark_boundaries

        with st.spinner("Calculando explicación LIME..."):
            imagen_np = np.array(
                imagen.resize((checkpoint["img_size"], checkpoint["img_size"])))

            def predict_fn(imgs):
                lote = []
                tf = transforms.Compose([
                    transforms.Resize(
                        (checkpoint["img_size"], checkpoint["img_size"])),
                    transforms.ToTensor(),
                    transforms.Normalize(checkpoint["mean"], checkpoint["std"]),
                ])
                for im in imgs:
                    lote.append(tf(Image.fromarray(im.astype("uint8"))))
                xb = torch.stack(lote)
                with torch.no_grad():
                    return torch.softmax(modelo(xb), dim=1).numpy()

            explainer = lime_image.LimeImageExplainer(random_state=42)
            exp = explainer.explain_instance(
                imagen_np.astype("double"), predict_fn, top_labels=1,
                hide_color=0, num_samples=500, random_seed=42)
            temp, mask = exp.get_image_and_mask(
                exp.top_labels[0], positive_only=False, num_features=8,
                hide_rest=False)
            fig, (a0, a1) = __import__("matplotlib.pyplot").subplots(1, 2,
                                                                     figsize=(9, 4))
            a0.imshow(imagen_np)
            a0.set_title("Original")
            a0.axis("off")
            a1.imshow(mark_boundaries(temp / 255.0, mask))
            a1.set_title("Regiones relevantes (verde apoya / rojo contradice)")
            a1.axis("off")
            st.pyplot(fig)
