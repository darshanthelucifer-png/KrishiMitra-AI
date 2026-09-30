import httpx
import sys

sys.stdout.reconfigure(encoding='utf-8')

def run_tests():
    client = httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=15.0)

    # 1. Health check
    res_health = client.get("/health")
    print("HEALTH CHECK:", res_health.status_code, res_health.json())
    assert res_health.status_code == 200

    # 2. Greeting "hi" in English
    res_hi_en = client.post("/chat", json={"query": "hi", "language": "en", "n_results": 3})
    print("\nCHAT 'hi' (EN):", res_hi_en.status_code)
    ans_en = res_hi_en.json()["answer"]
    print("ANSWER EN:", ans_en)
    assert "?" not in ans_en or "AgriSaarthi" in ans_en
    assert "????" not in ans_en

    # 3. Greeting "hello" in Kannada
    res_hi_kn = client.post("/chat", json={"query": "ನಮಸ್ಕಾರ", "language": "kn", "n_results": 3})
    print("\nCHAT 'ನಮಸ್ಕಾರ' (KN):", res_hi_kn.status_code)
    ans_kn = res_hi_kn.json()["answer"]
    print("ANSWER KN:", ans_kn[:80])
    assert "????" not in ans_kn

    # 4. Agricultural question "What is blast disease?" in English
    res_q_en = client.post("/chat", json={"query": "What is blast disease in ragi?", "language": "en", "n_results": 3})
    print("\nCHAT 'What is blast disease in ragi?' (EN):", res_q_en.status_code)
    q_ans_en = res_q_en.json()["answer"]
    print("ANSWER EN:\n", q_ans_en)
    assert "????" not in q_ans_en
    assert "blast" in q_ans_en.lower() or "finger millet" in q_ans_en.lower() or "ragi" in q_ans_en.lower()

    # 5. Disease diagnosis test with synthetic black spot image
    from PIL import Image, ImageDraw
    import io

    buf = io.BytesIO()
    img = Image.new("RGB", (120, 120), (45, 140, 45))
    draw = ImageDraw.Draw(img)
    draw.ellipse([30, 30, 55, 55], fill=(20, 15, 15))
    draw.ellipse([70, 60, 95, 85], fill=(15, 10, 10))
    img.save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    files = {"file": ("black_spot_leaf.jpg", img_bytes, "image/jpeg")}
    res_disease = client.post("/disease?language=en", files=files)
    print("\nDISEASE CHECK:", res_disease.status_code)
    diag = res_disease.json()
    print("DIAGNOSIS:", diag.get("crop"), "-", diag.get("disease_name"))
    print("CONFIDENCE:", diag.get("confidence"))
    print("SYMPTOMS:", diag.get("symptoms")[:2])
    print("TREATMENTS COUNT:", len(diag.get("treatments", [])))
    assert "Black Spot" in diag.get("disease_name") or diag.get("is_healthy") == False

    print("\n==========================================")
    print("ALL END-TO-END VERIFICATION CHECKS PASSED!")
    print("==========================================")

if __name__ == "__main__":
    run_tests()
