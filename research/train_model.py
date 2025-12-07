from ultralytics import YOLO
import os

def main():
    # Setup Paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    yaml_path = os.path.join(project_root, 'dataset', 'data.yaml')

    print(f"Dataset Config Path: {yaml_path}")
    
    if not os.path.exists(yaml_path):
        print(f"Error: data.yaml not found at {yaml_path}")
        return

    # Load Model
    model = YOLO('yolov8n.pt') 

    # Start Training
    print("Starting Training...")
    
    results = model.train(
        data=yaml_path, 
        epochs=15,          
        imgsz=640,
        batch=16,
        name='platelet_vision_run'
    )
    
    print("Training Complete.")
    print(f"Best model saved at: {results.save_dir}/weights/best.pt")

if __name__ == '__main__':
    main()