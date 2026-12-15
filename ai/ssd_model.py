"""SSDLite320 MobileNetV3 Large modeli ve uygulama çıkarım sözleşmesi."""

from __future__ import annotations

from functools import partial
import os
from threading import Lock

import torch
import torch.nn as nn
from torchvision.models.detection import (
    SSDLite320_MobileNet_V3_Large_Weights,
    ssdlite320_mobilenet_v3_large,
)
from torchvision.models.detection.ssdlite import SSDLiteClassificationHead
from torchvision.transforms.functional import to_tensor

from database.core import ROOT, local_path


# Model sözleşmesi: arka plan 0, ardından dört teknik sınıf.
CLASSES = ("plastic", "metal", "glass", "paper_cardboard")
LABEL_TO_CLASS = {index: code for index, code in enumerate(CLASSES, start=1)}
NUM_CLASSES = len(CLASSES) + 1


SSD_MODEL_CODE = "ssdlite320_mobilenetv3"
SSD_MODEL_NAME = "SSDLite320 MobileNetV3 Large"
SSD_FAMILY = "SSD"
SSD_ARCHITECTURE = "SSDLite320 MobileNetV3 Large"
SSD_VERSION = "Task02"
DEFAULT_SSD_CHECKPOINT = ROOT / "runs" / "ssd_task02" / "checkpoints" / "best.pt"
_SSD_PREDICTION_LOCK = Lock()


def _norm_layer():
    return partial(nn.BatchNorm2d, eps=0.001, momentum=0.03)


def build_ssd_model(num_classes=NUM_CLASSES, *, pretrained=True, freeze_backbone=False):
    """Resmî COCO ağırlıklarıyla SSD modelini kurar ve sınıf başlığını değiştirir."""

    weights = SSDLite320_MobileNet_V3_Large_Weights.DEFAULT if pretrained else None
    model = ssdlite320_mobilenet_v3_large(
        weights=weights,
        weights_backbone=None,
    )
    in_channels = [
        block[0][0].in_channels
        for block in model.head.classification_head.module_list
    ]
    num_anchors = model.anchor_generator.num_anchors_per_location()
    model.head.classification_head = SSDLiteClassificationHead(
        in_channels, num_anchors, num_classes, _norm_layer(),
    )
    if freeze_backbone:
        for parameter in model.backbone.parameters():
            parameter.requires_grad_(False)
    return model


def load_ssd_checkpoint(path=DEFAULT_SSD_CHECKPOINT, *, device="cpu", pretrained=False):
    """Eğitilmiş SSD checkpoint'ini yükler ve değerlendirme moduna alır."""

    path = local_path(path)
    if not path.is_file():
        raise FileNotFoundError(f"SSD checkpoint bulunamadı: {path}")
    # Demo paketindeki ağırlık yalnızca taşınabilir durum sözlüğüdür.
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    state = checkpoint.get("model", checkpoint) if isinstance(checkpoint, dict) else checkpoint
    model = build_ssd_model(pretrained=pretrained)
    model.load_state_dict(state)
    model.to(device)
    model.eval()
    return model, checkpoint


def ssd_detections(model, image, device="cpu", *, score_threshold=0.001):
    """Tek bir PIL görüntüsü için uygulama tespit sözleşmesini üretir."""

    # Modelin gerçek cihazını kullan; yanlış cihazda tensör-model uyuşmazlığını önle.
    parameter = next(model.parameters(), None)
    target = parameter.device if parameter is not None else device
    tensor_image = to_tensor(image.convert("RGB")).to(target)
    with _SSD_PREDICTION_LOCK, torch.inference_mode():
        previous_threshold = model.score_thresh
        model.score_thresh = float(score_threshold)
        try:
            output = model([tensor_image])[0]
        finally:
            model.score_thresh = previous_threshold
    detections = []
    for box, score, label in zip(output["boxes"], output["scores"], output["labels"]):
        confidence = float(score)
        if confidence < score_threshold:
            continue
        class_code = LABEL_TO_CLASS.get(int(label))
        if class_code is None:
            continue
        detections.append({
            "class": class_code,
            "confidence": confidence,
            "box": [float(value) for value in box.tolist()],
        })
    return detections


def make_ssd_predictor(model, device="cpu"):
    """``compare_image`` için fabrika sözleşmesine uygun SSD predictor üretir."""

    def factory():
        def predict(image, threshold):
            return ssd_detections(model, image, device, score_threshold=float(threshold))

        return predict

    return factory


def checkpoint_available(path=DEFAULT_SSD_CHECKPOINT):
    return local_path(path).is_file()


def ssd_device():
    """SSD çıkarımı için cihazı seçer; demo varsayılanı CPU'dur.

    ``RECYCLEVISION_DEVICE=cuda`` yalnızca CUDA bulunan yerel makinelerde
    isteğe bağlı hızlandırma sağlar. Çevrim içi demo CPU üzerinde çalışır.
    """

    requested = os.environ.get("RECYCLEVISION_DEVICE", "cpu").strip().lower()
    if requested == "cuda" and torch.cuda.is_available():
        return "cuda"
    return "cpu"
