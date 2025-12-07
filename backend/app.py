import os
import io
import warnings
import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
from analyzer import PlateletAnalyzer
from config import ScientificConfig

warnings.filterwarnings("ignore")

app = Flask(__name__)
CORS(app)

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'best.pt')

# Initialize Engine
try:
    analyzer = PlateletAnalyzer(MODEL_PATH)
    print(f"System initialized. Model loaded from: {MODEL_PATH}")
except Exception as e:
    print(f"Critical Error: Failed to load model. {e}")
    analyzer = None

def calculate_recovery_score(count, mpv):
    """
    Calculates a recovery score (1-10) based on platelet count and MPV.
    """
    score = 0
    
    if count > 150: score = 10
    elif count > 100: score = 7
    elif count > 50: score = 4
    else: score = 2
    
    # Biomarker bonus: High MPV indicates regeneration
    if count < 100 and mpv > 11.0:
        score += 3
        score = min(9, score)
        
    return min(10, score)

@app.route('/health', methods=['GET'])
def health_check():
    if analyzer:
        return jsonify({'status': 'online', 'service': 'PlateletVision API'}), 200
    return jsonify({'status': 'error', 'message': 'Model not loaded'}), 500

@app.route('/analyze', methods=['POST'])
def analyze_batch():
    if not analyzer:
        return jsonify({'error': 'Server configuration error: Model not loaded'}), 500

    files = []
    if 'files' in request.files:
        files = request.files.getlist('files')
    elif 'file' in request.files:
        files = [request.files['file']]

    if not files or files[0].filename == '':
        return jsonify({'error': 'No valid files provided'}), 400

    # Aggregation variables
    total_platelets = 0
    total_giants = 0
    all_volumes = []
    
    # Best Image Logic
    best_image_b64 = None
    max_giants_found = -1
    max_platelets_found = -1
    
    processed_count = 0

    print(f"Processing batch of {len(files)} images...")

    for file in files:
        try:
            file_bytes = file.read()
            result = analyzer.analyze_image(file_bytes)
            
            if 'error' in result: continue

            # Extract Data
            meta = result['metadata']
            total_platelets += meta['platelet_count']
            total_giants += meta['giant_count']
            all_volumes.extend(meta['volumes'])
            processed_count += 1

            # Select Best Representative Image
            is_best = False
            if meta['giant_count'] > max_giants_found:
                max_giants_found = meta['giant_count']
                is_best = True
            elif max_giants_found <= 0 and meta['platelet_count'] > max_platelets_found:
                max_platelets_found = meta['platelet_count']
                is_best = True
            
            if is_best or best_image_b64 is None:
                best_image_b64 = result['image']

        except Exception as e:
            print(f"Error processing file: {e}")
            continue

    if processed_count == 0:
        return jsonify({'error': 'Could not process images. Check format.'}), 400

    # Clinical Calculations
    avg_count_per_field = total_platelets / processed_count
    clinical_count = int(avg_count_per_field * ScientificConfig.HPF_CONVERSION_FACTOR / 1000)
    
    global_mpv = round(sum(all_volumes) / len(all_volumes), 2) if all_volumes else 0.0
    
    giant_pct = 0.0
    if total_platelets > 0:
        giant_pct = round((total_giants / total_platelets * 100), 1)

    recovery_score = calculate_recovery_score(clinical_count, global_mpv)

    return jsonify({
        'image': f"data:image/jpeg;base64,{best_image_b64}",
        'clinical_count': clinical_count,
        'mpv': global_mpv,
        'giant_pct': giant_pct,
        'recovery_score': recovery_score,
        'metadata': {'images_processed': processed_count}
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)