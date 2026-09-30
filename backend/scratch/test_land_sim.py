import asyncio
import io
import sys
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding='utf-8')

from app.services.land_visualizer_service import LandVisualizerService

async def test_simulation():
    # 1. Create synthetic barren soil image (Red Sandy Loam)
    buf = io.BytesIO()
    img = Image.new("RGB", (720, 540), (145, 80, 55)) # Warm red soil
    draw = ImageDraw.Draw(img)
    # Add sky/horizon
    draw.rectangle([0, 0, 720, 180], fill=(135, 206, 235)) # Sky
    # Add soil clods / texture
    for y in range(180, 540, 25):
        draw.line([0, y, 720, y], fill=(120, 65, 45), width=2)
    img.save(buf, format="JPEG")
    image_bytes = buf.getvalue()

    # 2. Run analysis
    res = await LandVisualizerService.analyze_and_simulate(
        image_bytes=image_bytes,
        latitude=12.9716,
        longitude=77.5946,
        language="kn"
    )

    print("SOIL ANALYSIS:", res["soil_analysis"])
    print("\nWEATHER CONTEXT:", res["weather_context"])
    print("\nSELECTED CROP:", res["selected_crop"])
    print("\nTOP CROPS COUNT:", len(res["top_crops"]))
    print("\nBLUEPRINT STEPS COUNT:", len(res["blueprint_steps"]))
    print("\nRECOMMENDED PRODUCTS COUNT:", len(res["recommended_products"]))
    print("BEFORE IMAGE DATA URL PREFIX:", res["before_image_data_url"][:40])
    print("AFTER IMAGE DATA URL PREFIX:", res["after_image_data_url"][:40])

    assert len(res["before_image_data_url"]) > 1000
    assert len(res["after_image_data_url"]) > 1000
    assert len(res["top_crops"]) >= 3
    assert len(res["recommended_products"]) >= 1

    print("\nLAND VISUALIZER BACKEND TEST PASSED!")

if __name__ == "__main__":
    asyncio.run(test_simulation())
