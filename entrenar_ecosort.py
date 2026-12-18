# =============================================================================
# IAI 540 - Trabajo final: EcoSort Hub
# Clasificación de residuos/materiales en logística inversa con CNN
# MobileNetV2 (transfer learning) + LIME - implementación PyTorch con GPU.
# Ejecutar en Visual Studio Code:  python entrenar_ecosort.py
# =============================================================================

import copy
import json
import os
import random

import matplotlib
matplotlib.use("Agg")  # guarda figuras sin abrir ventanas (VS Code / CI)
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from PIL import Image
from sklearn.metrics import (classification_report, confusion_matrix,
                             ConfusionMatrixDisplay, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.models import MobileNet_V2_Weights, mobilenet_v2

# -----------------------------------------------------------------------------
# Configuración reproducible
# -----------------------------------------------------------------------------
SEED = 42
IMG = 224
BATCH = 32
DATA_DIR = "dataset-resized"
FIG_DIR = "figuras"
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)
torch.cuda.manual_seed_all(SEED)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
os.makedirs(FIG_DIR, exist_ok=True)
print(f"Dispositivo: {DEVICE}")
if DEVICE.type == "cuda":
    print(f"GPU: {torch.cuda.get_device_name(0)}")


# -----------------------------------------------------------------------------
# 1. Lectura del dataset (TrashNet con estructura por carpetas de clase)
# -----------------------------------------------------------------------------
if not os.path.isdir(DATA_DIR):
    raise SystemExit(
        f"No se encontró la carpeta '{DATA_DIR}'. Descomprime dataset-resized.zip "
        "del dataset garythung/trashnet de Hugging Face en este directorio.")

clases = sorted([d for d in os.listdir(DATA_DIR)
                 if os.path.isdir(os.path.join(DATA_DIR, d))])
EXT_IMG = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
rutas, etiquetas = [], []
for idx, c in enumerate(clases):
    for f in os.listdir(f"{DATA_DIR}/{c}"):
        if os.path.splitext(f)[1].lower() not in EXT_IMG:
            continue
        rutas.append(f"{DATA_DIR}/{c}/{f}")
        etiquetas.append(idx)
rutas = np.array(rutas)
etiquetas = np.array(etiquetas)

print("Total de imágenes:", len(rutas))
conteo = np.bincount(etiquetas)
for c, n in zip(clases, conteo):
    print(f"{c:12s} {n:5d}  ({n / len(rutas):.1%})")


def guardar(ax, nombre):
    ax.figure.savefig(f"{FIG_DIR}/{nombre}", dpi=150, bbox_inches="tight")
    plt.close(ax.figure)


# Figura 1: distribución de clases
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.bar(clases, conteo, color="#1f6f8b")
ax.set_title("Distribución de clases del dataset")
ax.set_ylabel("Nº de imágenes")
guardar(ax, "01_distribucion_clases.png")

# Figura 2: ejemplo de cada clase
imgs_memoria = []
for p in rutas:
    imgs_memoria.append(Image.open(p).convert("RGB"))

fig, axs = plt.subplots(1, len(clases), figsize=(3 * len(clases), 3))
for i, c in enumerate(clases):
    axs[i].imshow(imgs_memoria[np.where(etiquetas == i)[0][0]])
    axs[i].set_title(c)
    axs[i].axis("off")
fig.tight_layout()
fig.savefig(f"{FIG_DIR}/02_ejemplos_clases.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# -----------------------------------------------------------------------------
# 2. Partición estratificada 70 / 15 / 15
# -----------------------------------------------------------------------------
X_tr, X_tmp, y_tr, y_tmp = train_test_split(
    np.arange(len(rutas)), etiquetas, test_size=0.30,
    stratify=etiquetas, random_state=SEED)
X_val, X_te, y_val, y_te = train_test_split(
    X_tmp, y_tmp, test_size=0.50, stratify=y_tmp, random_state=SEED)
print("Partición train/val/test:", len(X_tr), len(X_val), len(X_te))


class TrashDataset(Dataset):
    def __init__(self, indices, images, labels, transform=None):
        self.indices = indices
        self.images = images
        self.labels = labels
        self.transform = transform

    def __len__(self):
        return len(self.indices)

    def __getitem__(self, i):
        idx = self.indices[i]
        img = self.images[idx]
        if self.transform:
            img = self.transform(img)
        return img, self.labels[idx]


train_tf = transforms.Compose([
    transforms.Resize((IMG, IMG)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomAffine(degrees=10, scale=(0.9, 1.1)),  # rotación y zoom ±10%
    transforms.ColorJitter(contrast=0.1),                    # contraste ±10%
    transforms.ToTensor(),
    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])
eval_tf = transforms.Compose([
    transforms.Resize((IMG, IMG)),
    transforms.ToTensor(),
    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])

ds_tr = TrashDataset(X_tr, imgs_memoria, etiquetas, train_tf)
ds_val = TrashDataset(X_val, imgs_memoria, etiquetas, eval_tf)
ds_te = TrashDataset(X_te, imgs_memoria, etiquetas, eval_tf)

dl_tr = DataLoader(ds_tr, batch_size=BATCH, shuffle=True, num_workers=0)
dl_val = DataLoader(ds_val, batch_size=BATCH, shuffle=False, num_workers=0)
dl_te = DataLoader(ds_te, batch_size=BATCH, shuffle=False, num_workers=0)

# -----------------------------------------------------------------------------
# 3. Arquitectura: MobileNetV2 preentrenada + cabeza densa
# -----------------------------------------------------------------------------
def build_model(num_clases):
    model = mobilenet_v2(weights=MobileNet_V2_Weights.IMAGENET1K_V1)
    for p in model.parameters():
        p.requires_grad = False
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(in_features, num_clases),
    )
    return model


def descongelar_cola(model, n_bloques=4):
    # Fine-tuning parcial: descongela los últimos bloques de la base.
    for modulo in list(model.features)[-n_bloques:]:
        for p in modulo.parameters():
            p.requires_grad = True


model = build_model(len(clases)).to(DEVICE)

pesos = compute_class_weight("balanced", classes=np.unique(y_tr), y=y_tr)
class_weight = torch.tensor(pesos, dtype=torch.float32).to(DEVICE)

# -----------------------------------------------------------------------------
# 4. Entrenamiento en dos fases
# -----------------------------------------------------------------------------
def train_one_epoch(model, loader, criterion, optimizer):
    model.train()
    loss_total, correctos, n = 0.0, 0, 0
    for x, y in loader:
        x, y = x.to(DEVICE), y.to(DEVICE)
        optimizer.zero_grad()
        salida = model(x)
        loss = criterion(salida, y)
        loss.backward()
        optimizer.step()
        loss_total += loss.item() * x.size(0)
        correctos += (salida.argmax(1) == y).sum().item()
        n += x.size(0)
    return loss_total / n, correctos / n


@torch.no_grad()
def evaluate(model, loader, criterion):
    model.eval()
    loss_total, correctos, n = 0.0, 0, 0
    for x, y in loader:
        x, y = x.to(DEVICE), y.to(DEVICE)
        salida = model(x)
        loss_total += criterion(salida, y).item() * x.size(0)
        correctos += (salida.argmax(1) == y).sum().item()
        n += x.size(0)
    return loss_total / n, correctos / n


def fit(model, train_loader, val_loader, epochs, lr, patience=4):
    criterion = nn.CrossEntropyLoss(weight=class_weight)
    optimizer = optim.Adam(model.parameters(), lr=lr)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, factor=0.5, patience=2)
    historial = {"loss": [], "acc": [], "val_loss": [], "val_acc": []}
    mejor_loss = np.inf
    mejor_estado = copy.deepcopy(model.state_dict())
    sin_mejora = 0
    for ep in range(epochs):
        tr_loss, tr_acc = train_one_epoch(model, train_loader, criterion, optimizer)
        val_loss, val_acc = evaluate(model, val_loader, criterion)
        scheduler.step(val_loss)
        historial["loss"].append(tr_loss)
        historial["acc"].append(tr_acc)
        historial["val_loss"].append(val_loss)
        historial["val_acc"].append(val_acc)
        print(f"Época {ep + 1:2d}/{epochs} - loss {tr_loss:.4f} acc {tr_acc:.3f} "
              f"| val_loss {val_loss:.4f} val_acc {val_acc:.3f}")
        if val_loss < mejor_loss:
            mejor_loss = val_loss
            mejor_estado = copy.deepcopy(model.state_dict())
            sin_mejora = 0
        else:
            sin_mejora += 1
            if sin_mejora >= patience:
                print("Early stopping alcanzado.")
                break
    model.load_state_dict(mejor_estado)
    return historial


print("\n--- Fase 1: cabeza densa (base congelada) ---")
h1 = fit(model, dl_tr, dl_val, epochs=15, lr=1e-3)

print("\n--- Fase 2: fine-tuning de los últimos bloques ---")
descongelar_cola(model)
h2 = fit(model, dl_tr, dl_val, epochs=15, lr=1e-5)

# Figura 3: curvas de aprendizaje
acc = h1["acc"] + h2["acc"]
vacc = h1["val_acc"] + h2["val_acc"]
loss = h1["loss"] + h2["loss"]
vloss = h1["val_loss"] + h2["val_loss"]
limite = len(h1["loss"]) - 1
fig, axs = plt.subplots(1, 2, figsize=(11, 3.5))
axs[0].plot(acc, label="train")
axs[0].plot(vacc, label="val")
axs[0].axvline(limite, ls="--", c="gray")
axs[0].set_title("Accuracy")
axs[0].legend()
axs[1].plot(loss, label="train")
axs[1].plot(vloss, label="val")
axs[1].axvline(limite, ls="--", c="gray")
axs[1].set_title("Pérdida")
axs[1].legend()
fig.tight_layout()
fig.savefig(f"{FIG_DIR}/03_curvas_entrenamiento.png", dpi=150, bbox_inches="tight")
plt.close(fig)

# -----------------------------------------------------------------------------
# 5. Evaluación en el conjunto de prueba
# -----------------------------------------------------------------------------
@torch.no_grad()
def predict_proba(model, loader):
    model.eval()
    probs = []
    for x, _ in loader:
        x = x.to(DEVICE)
        probs.append(torch.softmax(model(x), dim=1).cpu().numpy())
    return np.concatenate(probs)


probs = predict_proba(model, dl_te)
y_pred = probs.argmax(axis=1)

reporte = classification_report(y_te, y_pred, target_names=clases, digits=3)
print("\n", reporte)
print("AUC macro (OvR):", round(roc_auc_score(y_te, probs, multi_class="ovr"), 4))

cm = confusion_matrix(y_te, y_pred)
ConfusionMatrixDisplay(cm, display_labels=clases).plot(
    cmap="Blues", xticks_rotation=45)
plt.title("Matriz de confusión - conjunto de prueba")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/04_matriz_confusion.png", dpi=150, bbox_inches="tight")
plt.close()

# -----------------------------------------------------------------------------
# 6. Guardar modelo y métricas
# -----------------------------------------------------------------------------
checkpoint = {
    "state_dict": model.state_dict(),
    "classes": clases,
    "img_size": IMG,
    "mean": IMAGENET_MEAN,
    "std": IMAGENET_STD,
}
torch.save(checkpoint, "ecosort_model.pt")

with open("metricas.json", "w", encoding="utf-8") as f:
    json.dump(classification_report(
        y_te, y_pred, target_names=clases, output_dict=True), f, indent=2)

# -----------------------------------------------------------------------------
# 7. Interpretabilidad con LIME
# -----------------------------------------------------------------------------
from lime import lime_image
from skimage.segmentation import mark_boundaries

explainer = lime_image.LimeImageExplainer(random_state=SEED)


def predict_fn(imgs):
    lote = []
    for im in imgs:
        lote.append(eval_tf(Image.fromarray(im.astype("uint8"))))
    x = torch.stack(lote).to(DEVICE)
    with torch.no_grad():
        return torch.softmax(model(x), dim=1).cpu().numpy()


def explicar(idx, etiqueta_real, nombre_archivo):
    img = np.array(imgs_memoria[idx].resize((IMG, IMG)))
    exp = explainer.explain_instance(
        img.astype("double"), predict_fn, top_labels=3,
        hide_color=0, num_samples=1000, random_seed=SEED)
    pred = exp.top_labels[0]
    ok = (pred == etiqueta_real)
    temp, mask = exp.get_image_and_mask(
        pred, positive_only=False, num_features=8, hide_rest=False)
    fig, ax = plt.subplots(1, 2, figsize=(8, 4))
    ax[0].imshow(img)
    ax[0].axis("off")
    ax[0].set_title(f"Real: {clases[etiqueta_real]}")
    ax[1].imshow(mark_boundaries(temp / 255.0, mask))
    ax[1].axis("off")
    ax[1].set_title(f"Pred: {clases[pred]} ({'OK' if ok else 'ERROR'})")
    fig.tight_layout()
    fig.savefig(f"{FIG_DIR}/{nombre_archivo}", dpi=150, bbox_inches="tight")
    plt.close(fig)


random.seed(SEED)
aciertos = [int(i) for i in range(len(y_te)) if y_pred[i] == y_te[i]]
errores = [int(i) for i in range(len(y_te)) if y_pred[i] != y_te[i]]
for k, i in enumerate(random.sample(aciertos, 4)):
    explicar(X_te[i], int(y_te[i]), f"05_lime_correcto_{k + 1}.png")
for k, i in enumerate(random.sample(errores, min(3, len(errores)))):
    explicar(X_te[i], int(y_te[i]), f"06_lime_error_{k + 1}.png")

print("\nListo: modelo (ecosort_model.pt), métricas (metricas.json) y "
      "figuras generadas en /figuras.")
