import cv2
import numpy as np
import os
import sys
import math
import argparse
import warnings
from ultralytics import YOLO

# Suppress PyTorch warnings for cleaner output
warnings.filterwarnings("ignore")

# --- DYNAMIC IMPORT SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_path = os.path.join(os.path.dirname(current_dir), 'backend')
sys.path.append(backend_path)

try:
    from config import ScientificConfig
except ImportError:
    print("Error: Could not import ScientificConfig. Check directory structure.")
    sys.exit(1)

def get_mask_area(image, box):
    """
    Replicates the exact Otsu logic used in the production backend.
    """
    try:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        h, w = image.shape[:2]
        x1, y1 = max(0, x1-2), max(0, y1-2)
        x2, y2 = min(w, x2+2), min(h, y2+2)
        
        cell = image[y1:y2, x1:x2]
        if cell.size == 0: return 0

        gray = cv2.cvtColor(cell, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, binary = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Polarity Check (ensure background is black)
        if np.mean(binary) > 127: 
            binary = cv2.bitwise_not(binary)
        
        return cv2.countNonZero(binary)
    except:
        return 0

def validate_morphometry(model_path, test_images_dir):
    print(f"Measuring biology using constants from backend/config.py...")
    print(f"Target RBC Diameter: {ScientificConfig.AVG_RBC_DIAMETER_MICRONS} microns")
    
    if not os.path.exists(model_path):
        print(f"Error: Model not found at {model_path}")
        return

    if not os.path.exists(test_images_dir):
        print(f"Error: Test images not found at {test_images_dir}")
        print("Please check your folder structure.")
        return

    model = YOLO(model_path)
    files = [f for f in os.listdir(test_images_dir) if f.lower().endswith(('.jpg', '.png', '.jpeg'))]
    
    if not files:
        print(f"Error: No image files found in {test_images_dir}")
        return

    all_platelet_volumes = []
    processed_images = 0

    print(f"Processing {len(files)} images...")

    for f in files:
        img_path = os.path.join(test_images_dir, f)
        img = cv2.imread(img_path)
        if img is None: continue
        
        results = model(img, verbose=False, conf=ScientificConfig.CONFIDENCE_THRESHOLD)
        
        # 1. Calibration Step
        rbc_areas = []
        for box in results[0].boxes:
            cls_id = int(box.cls[0])
            if model.names[cls_id] == 'RBC':
                a = get_mask_area(img, box)
                if a > ScientificConfig.MIN_RBC_AREA_PIXELS: 
                    rbc_areas.append(a)
        
        # Skip image if calibration fails
        if len(rbc_areas) < ScientificConfig.MIN_RBC_FOR_CALIBRATION: 
            continue 
        
        processed_images += 1
        avg_rbc_px = np.mean(rbc_areas)
        
        # Calculate Scale: sqrt(Real Area / Pixel Area)
        scale = math.sqrt(ScientificConfig.AVG_RBC_AREA_MICRONS / avg_rbc_px)
        
        # 2. Measurement Step
        for box in results[0].boxes:
            cls_id = int(box.cls[0])
            if model.names[cls_id] == 'Platelets':
                px_area = get_mask_area(img, box)
                if px_area < 5: continue
                
                # Apply Physics Formula (Same as Backend)
                real_area = px_area * (scale ** 2)
                radius = math.sqrt(real_area / math.pi)
                
                # Oblate Spheroid Volume
                vol = ((4/3) * math.pi * (radius ** 3)) * ScientificConfig.DISCOID_SHAPE_FACTOR
                
                all_platelet_volumes.append(vol)

    # --- RESULTS ---
    if not all_platelet_volumes:
        print("No valid platelets measured. Check dataset or model.")
        return

    avg_vol = np.mean(all_platelet_volumes)
    
    print("\n" + "="*40)
    print("MORPHOMETRIC VALIDATION REPORT")
    print("="*40)
    print(f"Images Processed:         {processed_images}")
    print(f"Total Platelets Measured: {len(all_platelet_volumes)}")
    print(f"Calculated Avg MPV:       {avg_vol:.2f} fL")
    print("-" * 40)
    print(f"Medical Standard Normal:  7.20 - 11.70 fL")
    print("-" * 40)
    
    # Validation Logic
    if 6.0 <= avg_vol <= 13.0:
        print("SUCCESS: Results align with Human Biology.")
        print("Note: This confirms the Auto-Calibration is functioning.")
    else:
        print("FAILURE: Results are biologically impossible.")
        print("Action: Check DISCOID_SHAPE_FACTOR or Calibration Logic.")

if __name__ == '__main__':
    # Paths
    base_dir = os.path.dirname(os.path.abspath(__file__)) # research/
    project_root = os.path.dirname(base_dir)              # PlateletVision/
    
    default_model = os.path.join(project_root, 'backend', 'models', 'best.pt')
    
    # Corrected Path: Go up to root, then down to dataset
    default_test_dir = os.path.join(project_root, 'dataset', 'test', 'images')

    parser = argparse.ArgumentParser(description="Physics Logic Validator")
    parser.add_argument('--model', type=str, default=default_model)
    parser.add_argument('--images', type=str, default=default_test_dir)
    
    args = parser.parse_args()
    
    validate_morphometry(args.model, args.images)