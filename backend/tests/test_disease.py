"""Leaf disease endpoint. Hosted models are mocked: these tests check that we never invent a
diagnosis, a confidence number or a treatment."""

import io
from unittest.mock import AsyncMock, patch

from fastapi import status
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.ai.vision import Prediction, parse_label
from app.schemas.chat import ChatResponse, Citation


def make_leaf_image(healthy: bool = True, dark: bool = False, no_leaf: bool = False) -> bytes:
    """Generates valid JPEG images simulating field crop leaves."""
    if no_leaf:
        # Non-foliage gray surface (e.g. wall/keyboard)
        img = Image.new("RGB", (160, 160), color=(140, 140, 140))
    elif dark:
        # Very dark photo (< 30 mean luminance)
        img = Image.new("RGB", (160, 160), color=(15, 18, 15))
    else:
        # Green plant foliage
        img = Image.new("RGB", (160, 160), color=(45, 145, 50))
        draw = ImageDraw.Draw(img)
        if not healthy:
            # Draw necrotic brown lesions with dark centers
            draw.ellipse([30, 30, 75, 75], fill=(115, 70, 30))
            draw.ellipse([45, 45, 60, 60], fill=(25, 20, 20))
            draw.ellipse([85, 80, 125, 120], fill=(110, 65, 25))
            draw.ellipse([95, 90, 110, 105], fill=(25, 20, 20))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _predict(*preds):
    return patch("app.ai.vision.classify", new=AsyncMock(return_value=list(preds)))


def _no_vlm():
    return patch("app.ai.vision.describe_symptoms", new=AsyncMock(return_value=None))


def _post(client, lang="kn", healthy=False):
    leaf = make_leaf_image(healthy=healthy)
    return client.post(
        f"/api/v1/disease?language={lang}", files={"file": ("leaf.jpg", io.BytesIO(leaf), "image/jpeg")}
    )


def test_parse_classifier_labels():
    assert parse_label("Tomato___Early_blight") == ("Tomato", "Early blight")
    assert parse_label("Tomato with Late Blight") == ("Tomato", "Late blight")
    assert parse_label("healthy") == (None, "Healthy")


def test_confident_diagnosis_uses_book_advice_and_real_scores(client: TestClient):
    rag = ChatResponse(
        answer="- ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ [1]",
        citations=[Citation(book="ಟೊಮೆಟೊ ಕೈಪಿಡಿ", page=7, excerpt="...")],
        language="kn",
        sources_found=True,
        model_used="extractive",
    )
    with (
        _predict(
            Prediction("Tomato___Early_blight", "Tomato", "Early blight", 0.88),
            Prediction("Tomato___Late_blight", "Tomato", "Late blight", 0.07),
            Prediction("Tomato___Septoria_leaf_spot", "Tomato", "Septoria leaf spot", 0.03),
        ),
        _no_vlm(),
        patch("app.services.disease_service.RAGService.answer", new=AsyncMock(return_value=rag)) as ask,
    ):
        data = _post(client).json()
    assert data["status"] == "diagnosed"
    assert data["confidence"] == 0.88
    assert [c["likelihood"] for c in data["top_causes"]] == [0.88, 0.07, 0.03]
    assert data["advice"] == rag.answer and data["citations"][0]["page"] == 7
    assert "Early blight" in ask.await_args.args[0].query and "Tomato" in ask.await_args.args[0].query


def test_no_book_support_means_no_advice(client: TestClient):
    rag = ChatResponse(answer="not sure", citations=[], language="en", sources_found=False, model_used="gate")
    with (
        _predict(Prediction("Tomato___Early_blight", "Tomato", "Early blight", 0.9)),
        _no_vlm(),
        patch("app.services.disease_service.RAGService.answer", new=AsyncMock(return_value=rag)),
    ):
        data = _post(client, "en").json()
    assert data["status"] == "diagnosed" and data["advice"] is None and data["citations"] == []
    assert len(data["follow_up_questions"]) >= 2


def test_detect_disease_follow_up_questions_present(client: TestClient):
    """Low classifier score -> uncertain: 3 possibilities, follow-up questions, no treatment."""
    with (
        _predict(
            Prediction("Tomato___Early_blight", "Tomato", "Early blight", 0.41),
            Prediction("Tomato___Target_Spot", "Tomato", "Target spot", 0.33),
            Prediction("Tomato___Bacterial_spot", "Tomato", "Bacterial spot", 0.12),
        ),
        _no_vlm(),
        patch("app.services.disease_service.RAGService.answer", new=AsyncMock()) as ask,
    ):
        data = _post(client).json()
    assert data["status"] == "uncertain" and data["advice"] is None
    assert len(data["top_causes"]) == 3
    assert len(data["follow_up_questions"]) >= 2 and any("ಬೆಳೆ" in q for q in data["follow_up_questions"])
    ask.assert_not_awaited()


def test_healthy_leaf(client: TestClient):
    with _predict(Prediction("Tomato___healthy", "Tomato", "Healthy", 0.97)), _no_vlm():
        data = _post(client, "en", healthy=True).json()
    assert data["status"] == "healthy" and data["advice"] is None


def test_classifier_down_returns_503_not_a_guess(client: TestClient):
    with patch("app.ai.vision.classify", new=AsyncMock(return_value=None)), _no_vlm():
        resp = _post(client)
    assert resp.status_code == 503 and resp.json()["detail"] == "diagnosis_unavailable"


def test_detect_disease_quality_gating_dark_photo(client: TestClient):
    """Verify that too dark / underexposed images are gracefully gated with guidance."""
    dark_bytes = make_leaf_image(dark=True)
    file_payload = {"file": ("dark_photo.jpg", io.BytesIO(dark_bytes), "image/jpeg")}

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "retake_photo"
    assert data["image_quality"] is not None
    assert data["image_quality"]["is_valid"] is False
    assert data["image_quality"]["issue"] == "too_dark"
    assert "ಕತ್ತಲೆಯಾಗಿದೆ" in data["image_quality"]["guidance"]


def test_detect_disease_quality_gating_no_leaf(client: TestClient):
    """Verify that photos lacking plant tissue are gated with retake guidance."""
    no_leaf_bytes = make_leaf_image(no_leaf=True)
    file_payload = {"file": ("keyboard_surface.jpg", io.BytesIO(no_leaf_bytes), "image/jpeg")}

    response = client.post("/api/v1/disease?language=en", files=file_payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "retake_photo"
    assert data["image_quality"] is not None
    assert data["image_quality"]["is_valid"] is False
    assert data["image_quality"]["issue"] == "no_leaf_detected"
    assert "No plant leaf" in data["image_quality"]["guidance"]


def test_detect_disease_invalid_file_type_rejected(client: TestClient):
    """Verify rejection of non-image file uploads (e.g. text documents)."""
    text_content = b"This is a text document, not a plant leaf image."
    file_payload = {"file": ("document.txt", io.BytesIO(text_content), "text/plain")}

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Unsupported image format" in response.json()["detail"]


def test_detect_disease_empty_file_rejected(client: TestClient):
    """Verify rejection of empty 0-byte file uploads."""
    file_payload = {"file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")}

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "empty" in response.json()["detail"].lower()
