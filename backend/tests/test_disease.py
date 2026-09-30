"""
Automated unit tests for Phase 3: Reliable Leaf Disease Detection on Field Photos.
Tests:
1. Quality Gating: Rejection of dark photos and non-leaf photos with helpful farmer guidance.
2. VLM Structured Symptoms: Geometry, color, chlorosis, and mould descriptions.
3. Multi-Hypothesis Ensemble: Top-3 candidate causes with likelihoods and physical checks.
4. Grounded RAG Treatments: Organic, chemical with safety warnings, and cultural steps.
5. Calibrated Confidence: Never presented as certain; always includes advisory disclaimer.
6. Follow-up Questions: Prompted when diagnostic confidence is low or ambiguous.
"""

import io
from PIL import Image, ImageDraw
import pytest
from fastapi import status
from fastapi.testclient import TestClient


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


def test_detect_disease_ragi_blast_success(client: TestClient):
    """Verify Phase 3 ensemble diagnosis, Top-3 causes, and citations for Ragi blast."""
    leaf_bytes = make_leaf_image(healthy=False)
    file_payload = {
        "file": ("ragi_blast_sample.jpg", io.BytesIO(leaf_bytes), "image/jpeg")
    }

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert "crop" in data
    assert "disease_name" in data
    assert data["is_healthy"] is False
    assert 0.50 <= data["confidence"] <= 0.95  # Calibrated, never 100%
    assert data["language"] == "kn"

    # Verify Top-3 candidate causes
    assert "top_causes" in data
    assert len(data["top_causes"]) == 3
    for c in data["top_causes"]:
        assert "disease_name" in c
        assert "likelihood" in c
        assert 0.0 <= c["likelihood"] <= 1.0
        assert "what_to_check" in c

    # Verify physical confirmation cues
    assert "what_to_check_to_confirm" in data
    assert len(data["what_to_check_to_confirm"]) > 0

    # Verify VLM symptoms
    assert "visual_symptoms" in data
    assert data["visual_symptoms"] is not None

    # Verify treatments with safety notes
    assert len(data["treatments"]) >= 2
    has_safety_note = any(t.get("safety_notes") is not None for t in data["treatments"])
    assert has_safety_note is True

    # Verify KVK escalation trigger & disclaimer
    assert "when_to_consult_expert" in data
    assert "KVK" in data["when_to_consult_expert"] or "ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರ" in data["when_to_consult_expert"]
    assert "disclaimer" in data
    assert len(data["disclaimer"]) > 10


def test_detect_disease_healthy_leaf_english(client: TestClient):
    """Verify diagnosis and preventive organic treatment for healthy leaf photo."""
    healthy_bytes = make_leaf_image(healthy=True)
    file_payload = {
        "file": ("healthy_crop_leaf.png", io.BytesIO(healthy_bytes), "image/png")
    }

    response = client.post("/api/v1/disease?language=en", files=file_payload)
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["is_healthy"] is True
    assert data["severity"] == "none"
    assert data["language"] == "en"
    assert any("organic" in t["category"].lower() for t in data["treatments"])
    assert data["confidence"] <= 0.95


def test_detect_disease_quality_gating_dark_photo(client: TestClient):
    """Verify that too dark / underexposed images are gracefully gated with guidance."""
    dark_bytes = make_leaf_image(dark=True)
    file_payload = {
        "file": ("dark_photo.jpg", io.BytesIO(dark_bytes), "image/jpeg")
    }

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["confidence"] == 0.0
    assert data["image_quality"] is not None
    assert data["image_quality"]["is_valid"] is False
    assert data["image_quality"]["issue"] == "too_dark"
    assert "ಕತ್ತಲೆಯಾಗಿದೆ" in data["image_quality"]["guidance"]


def test_detect_disease_quality_gating_no_leaf(client: TestClient):
    """Verify that photos lacking plant tissue are gated with retake guidance."""
    no_leaf_bytes = make_leaf_image(no_leaf=True)
    file_payload = {
        "file": ("keyboard_surface.jpg", io.BytesIO(no_leaf_bytes), "image/jpeg")
    }

    response = client.post("/api/v1/disease?language=en", files=file_payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["confidence"] == 0.0
    assert data["image_quality"] is not None
    assert data["image_quality"]["is_valid"] is False
    assert data["image_quality"]["issue"] == "no_leaf_detected"
    assert "No plant leaf" in data["image_quality"]["guidance"]


def test_detect_disease_follow_up_questions_present(client: TestClient):
    """Verify that follow-up field questions are populated to avoid blind guessing."""
    leaf_bytes = make_leaf_image(healthy=False)
    file_payload = {
        "file": ("uncertain_crop.jpg", io.BytesIO(leaf_bytes), "image/jpeg")
    }

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "follow_up_questions" in data
    assert len(data["follow_up_questions"]) >= 2
    # Verify field questions ask about age, weather, spreading
    assert any("ದಿನಗಳಾಗಿವೆ" in q for q in data["follow_up_questions"])


def test_detect_disease_invalid_file_type_rejected(client: TestClient):
    """Verify rejection of non-image file uploads (e.g. text documents)."""
    text_content = b"This is a text document, not a plant leaf image."
    file_payload = {
        "file": ("document.txt", io.BytesIO(text_content), "text/plain")
    }

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Invalid file type" in response.json()["detail"]


def test_detect_disease_empty_file_rejected(client: TestClient):
    """Verify rejection of empty 0-byte file uploads."""
    file_payload = {
        "file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")
    }

    response = client.post("/api/v1/disease?language=kn", files=file_payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "empty" in response.json()["detail"].lower()
