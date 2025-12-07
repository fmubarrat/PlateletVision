import os
import sys
import argparse
import warnings
from ultralytics import YOLO

# Suppress PyTorch warnings for a cleaner professional report
warnings.filterwarnings("ignore")

def validate_model(model_path, data_yaml):
    print("🚀 Starting Detection Validation...")
    
    if not os.path.exists(model_path):
        print(f"❌ Error: Model not found at {model_path}")
        print("   Did you copy 'best.pt' to the backend/models folder?")
        return

    if not os.path.exists(data_yaml):
        print(f"❌ Error: data.yaml not found at {data_yaml}")
        return

    # 1. Load the trained model
    try:
        model = YOLO(model_path)
    except Exception as e:
        print(f"Error loading model: {e}")
        return

    # 2. Run standard validation on the 'test' split
    print(f"   Validating against {os.path.basename(data_yaml)}...")
    metrics = model.val(data=data_yaml, split='test', verbose=False)

    # 3. Print Professional Report
    print("\n" + "="*40)
    print("📊 DETECTION ACCURACY REPORT")
    print("="*40)
    print(f"Model:     {os.path.basename(model_path)}")
    print("-" * 40)
    print(f"Precision: {metrics.box.mp:.2%}")
    print(f"Recall:    {metrics.box.mr:.2%}")
    print(f"mAP@50:    {metrics.box.map50:.2%} (Primary Metric)")
    print("="*40)
    
    # 4. Grading Logic
    if metrics.box.map50 > 0.8:
        print("✅ STATUS: EXCELLENT")
    elif metrics.box.map50 > 0.6:
        print("⚠️ STATUS: GOOD")
    else:
        print("❌ STATUS: NEEDS RETRAINING")

if __name__ == '__main__':
    # 1. Calculate Paths dynamically
    script_dir = os.path.dirname(os.path.abspath(__file__)) # research/
    project_root = os.path.dirname(script_dir)              # PlateletVision/
    
    # 2. Define Defaults based on your Project Structure
    # Model is in backend/models/
    default_model = os.path.join(project_root, 'backend', 'models', 'best.pt')
    
    # Dataset is in dataset/ (Sibling to research)
    default_yaml = os.path.join(project_root, 'dataset', 'data.yaml')

    # 3. Parse Arguments
    parser = argparse.ArgumentParser(description="YOLO Validation Tool")
    parser.add_argument('--model', type=str, default=default_model, help='Path to best.pt')
    parser.add_argument('--data', type=str, default=default_yaml, help='Path to data.yaml')
    
    args = parser.parse_args()
    
    validate_model(args.model, args.data)