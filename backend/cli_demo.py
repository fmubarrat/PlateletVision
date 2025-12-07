import os
import sys
import cv2
import base64
import numpy as np
import argparse
from analyzer import PlateletAnalyzer

def save_base64_image(b64_string, output_path):
    """Decodes base64 string and saves to file."""
    try:
        img_data = base64.b64decode(b64_string)
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        cv2.imwrite(output_path, img)
        return True
    except Exception as e:
        print(f"Error saving image: {e}")
        return False

def main():
    # Argument parser for professional CLI usage
    parser = argparse.ArgumentParser(description="Local CLI Analysis Tool")
    parser.add_argument('--image', type=str, required=True, help="Path to the input image file")
    parser.add_argument('--output', type=str, default="result_cli.jpg", help="Path to save the output image")
    args = parser.parse_args()

    # Path configuration
    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(base_dir, 'models', 'best.pt')

    if not os.path.exists(model_path):
        print(f"Error: Model not found at {model_path}")
        sys.exit(1)

    if not os.path.exists(args.image):
        print(f"Error: Input image not found at {args.image}")
        sys.exit(1)

    # Initialize Logic Engine
    print("Initializing Engine...")
    try:
        analyzer = PlateletAnalyzer(model_path)
    except Exception as e:
        print(f"Initialization Failed: {e}")
        sys.exit(1)

    # Read Image
    print(f"Analyzing: {args.image}")
    with open(args.image, 'rb') as f:
        image_bytes = f.read()

    # Execute Analysis
    try:
        result = analyzer.analyze_image(image_bytes)
        
        if 'error' in result:
            print(f"Analysis Error: {result['error']}")
            sys.exit(1)

        # Extract Metrics
        meta = result['metadata']
        print("-" * 30)
        print("ANALYSIS REPORT")
        print("-" * 30)
        print(f"Platelet Count:     {meta.get('platelet_count', 0)}")
        print(f"Giant Platelets:    {meta.get('giant_count', 0)}")
        print(f"Mean Volume (MPV):  {meta.get('mpv', 0)} fL")
        print("-" * 30)

        # Save Result Image
        if save_base64_image(result['image'], args.output):
            print(f"Visual result saved to: {args.output}")

    except Exception as e:
        print(f"Runtime Error: {e}")

if __name__ == "__main__":
    main()