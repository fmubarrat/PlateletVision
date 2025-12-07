import cv2
import numpy as np
import math
import base64
from ultralytics import YOLO
from config import ScientificConfig

class PlateletAnalyzer:
    def __init__(self, model_path):
        """Initialize the AI Model."""
        self.model = YOLO(model_path)

    def analyze_image(self, image_bytes):
        """
        Main pipeline: Decode -> Detect -> Calibrate -> Measure -> Visualise
        """
        # 1. Decode Image
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            return {'error': 'Invalid image format'}

        # 2. Run AI Inference
        results = self.model(img, conf=ScientificConfig.CONFIDENCE_THRESHOLD, verbose=False)
        result = results[0]

        # 3. Extract Objects
        rbcs = []
        platelets = []

        for box in result.boxes:
            cls_id = int(box.cls[0])
            label = self.model.names[cls_id]
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Get precise pixel area (removing background noise)
            area_px = self._get_precise_mask_area(img, x1, y1, x2, y2)

            if label == 'RBC':
                rbcs.append({'area': area_px})
            elif label == 'Platelets':
                platelets.append({'box': (x1,y1,x2,y2), 'area': area_px})

        # 4. Auto-Calibration (The Science)
        scale = self._calibrate_scale(rbcs)

        # 5. Measure Platelets
        analysis = self._measure_platelets(img, platelets, scale)

        # 6. Encode Result
        return {
            'image': self._encode_image(img),
            'metadata': {
                'platelet_count': len(platelets),
                'giant_count': analysis['giant_count'],
                'mpv': analysis['mpv'],
                'volumes': analysis['volumes']
            }
        }

    def _get_precise_mask_area(self, img, x1, y1, x2, y2):
        """Uses Otsu Thresholding to count actual cell pixels inside the box."""
        try:
            crop = img[y1:y2, x1:x2]
            if crop.size == 0: return 0
            
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Polarity check: Ensure background is black
            if np.mean(binary) > 127: 
                binary = cv2.bitwise_not(binary)
                
            return cv2.countNonZero(binary)
        except:
            return (x2-x1)*(y2-y1) # Fallback

    def _calibrate_scale(self, rbcs):
        """Calculates microns_per_pixel using RBCs."""
        valid_rbcs = [r['area'] for r in rbcs if r['area'] > ScientificConfig.MIN_RBC_AREA_PIXELS]
        
        if len(valid_rbcs) < ScientificConfig.MIN_RBC_FOR_CALIBRATION:
            return ScientificConfig.DEFAULT_MICRONS_PER_PIXEL

        avg_px_area = np.mean(valid_rbcs)
        real_area = ScientificConfig.AVG_RBC_AREA_MICRONS
        # Scale = sqrt(Real Area / Pixel Area)
        return math.sqrt(real_area / avg_px_area)

    def _measure_platelets(self, img, platelets, scale):
        volumes = []
        giants = 0

        for p in platelets:
            if p['area'] < 5: continue
            
            # Pixel Area -> Real Area -> Radius -> Volume
            area_um = p['area'] * (scale ** 2)
            radius_um = math.sqrt(area_um / math.pi)
            vol_fl = (4/3) * math.pi * (radius_um ** 3) * ScientificConfig.DISCOID_SHAPE_FACTOR
            
            volumes.append(vol_fl)

            # Draw on Image
            x1, y1, x2, y2 = p['box']
            if vol_fl > ScientificConfig.GIANT_PLATELET_THRESHOLD_FL:
                giants += 1
                color = (0, 0, 255) # Red
                label = f"{vol_fl:.1f}fL"
            else:
                color = (0, 255, 0) # Green
                label = f"{vol_fl:.1f}"

            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(img, label, (x1, y1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        avg_mpv = round(sum(volumes) / len(volumes), 2) if volumes else 0
        return {'mpv': avg_mpv, 'giant_count': giants, 'volumes': volumes}

    def _encode_image(self, img):
        _, buffer = cv2.imencode('.jpg', img)
        return base64.b64encode(buffer).decode('utf-8')