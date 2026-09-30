import asyncio
from app.ai.vision import VisionService, PLANT_DISEASE_CATALOG
from PIL import Image, ImageDraw
import io

def make_test_image(mode: str) -> bytes:
    buf = io.BytesIO()
    if mode == "healthy":
        # Bright uniform green leaf
        img = Image.new("RGB", (120, 120), (34, 139, 34))
        draw = ImageDraw.Draw(img)
        draw.ellipse([20, 20, 100, 100], fill=(50, 180, 50))
    elif mode == "black_spot":
        # Green leaf with distinct dark necrotic lesions
        img = Image.new("RGB", (120, 120), (45, 140, 45))
        draw = ImageDraw.Draw(img)
        # Add multiple black necrotic spots
        draw.ellipse([30, 30, 55, 55], fill=(20, 15, 15))
        draw.ellipse([70, 60, 95, 85], fill=(15, 10, 10))
        draw.ellipse([20, 80, 40, 100], fill=(25, 20, 20))
    elif mode == "brown_spot":
        # Pale green leaf with yellowish brown spots
        img = Image.new("RGB", (120, 120), (130, 115, 60))
        draw = ImageDraw.Draw(img)
        draw.ellipse([30, 30, 70, 70], fill=(150, 75, 20))
    elif mode == "areca_rot":
        # Dark rotting water-soaked
        img = Image.new("RGB", (120, 120), (30, 30, 30))
    img.save(buf, format="JPEG")
    return buf.getvalue()

async def run_tests():
    # 1. Test generic image filenames
    healthy_bytes = make_test_image("healthy")
    res_healthy = await VisionService.classify_leaf(healthy_bytes, "camera_capture.jpg")
    print(f"Generic Healthy Leaf -> {res_healthy['disease_name']} (Healthy: {res_healthy['is_healthy']})")
    assert res_healthy["is_healthy"] == True, f"Expected healthy but got {res_healthy}"

    black_bytes = make_test_image("black_spot")
    res_black = await VisionService.classify_leaf(black_bytes, "camera_capture.jpg")
    print(f"Generic Black Spot -> {res_black['disease_name']} (Healthy: {res_black['is_healthy']})")
    assert "Black Spot" in res_black["disease_name"], f"Expected Black Spot but got {res_black}"

    brown_bytes = make_test_image("brown_spot")
    res_brown = await VisionService.classify_leaf(brown_bytes, "camera_capture.jpg")
    print(f"Generic Brown Spot -> {res_brown['disease_name']} (Healthy: {res_brown['is_healthy']})")
    assert "Brown Spot" in res_brown["disease_name"], f"Expected Brown Spot but got {res_brown}"

    # 2. Test keyword filename
    res_kw = await VisionService.classify_leaf(black_bytes, "Black-Spot-Diplocarpon-rosae-GettyImages.jpg")
    print(f"Keyword Filename Black Spot -> {res_kw['disease_name']}")
    assert "Black Spot" in res_kw["disease_name"]

    print("\nALL VISION CLASSIFICATION TESTS PASSED!")

if __name__ == "__main__":
    asyncio.run(run_tests())
