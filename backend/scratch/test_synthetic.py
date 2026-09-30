import sys
import os
sys.path.insert(0, os.path.abspath("."))
import time
from PIL import Image, ImageDraw
import io

def create_synthetic_leaf(leaf_type: str) -> bytes:
    img = Image.new("RGB", (200, 200), (34, 139, 34)) # base green leaf
    draw = ImageDraw.Draw(img)
    
    if leaf_type == "healthy":
        draw.ellipse([20, 20, 180, 180], fill=(45, 160, 45))
    elif leaf_type == "target_rings": # Early Blight
        draw.ellipse([40, 40, 160, 160], fill=(60, 140, 50))
        # Concentric rings
        draw.ellipse([70, 70, 130, 130], fill=(160, 140, 40)) # chlorotic halo
        draw.ellipse([75, 75, 125, 125], fill=(90, 50, 20)) # brown ring
        draw.ellipse([85, 85, 115, 115], fill=(130, 70, 25)) # inner ring
        draw.ellipse([92, 92, 108, 108], fill=(30, 20, 15)) # dark core
    elif leaf_type == "spindle_blast": # Blast
        draw.ellipse([30, 30, 170, 170], fill=(55, 145, 45))
        # Diamond / spindle shape with ash center
        draw.polygon([(60, 100), (100, 70), (140, 100), (100, 130)], fill=(120, 50, 25))
        draw.polygon([(75, 100), (100, 80), (125, 100), (100, 120)], fill=(180, 180, 180)) # ash center
    elif leaf_type == "black_spot": # Black Spot
        draw.ellipse([20, 20, 180, 180], fill=(50, 140, 50))
        draw.ellipse([50, 50, 85, 85], fill=(20, 18, 18))
        draw.ellipse([110, 80, 145, 115], fill=(15, 15, 15))
        draw.ellipse([70, 120, 100, 150], fill=(25, 20, 20))
    elif leaf_type == "mildew_white": # Powdery / Late Blight mildew
        draw.ellipse([20, 20, 180, 180], fill=(45, 130, 45))
        draw.ellipse([60, 60, 140, 140], fill=(220, 220, 215)) # white fungal bloom
    elif leaf_type == "yellow_curl": # Leaf Curl / Chlorosis
        draw.ellipse([20, 20, 180, 180], fill=(190, 180, 50)) # yellowing
        draw.ellipse([50, 50, 150, 150], fill=(210, 195, 40))
        
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()

print("Synthetic test generator ready", flush=True)
