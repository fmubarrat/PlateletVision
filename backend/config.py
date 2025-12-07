# backend/config.py
import math

class ScientificConfig:
    # =====================================================
    #  BIOLOGICAL CONSTANTS (Source: Medical Literature)
    # =====================================================
    
    # Human Red Blood Cells (RBC) are stable at ~7.5 microns diameter.
    # We use this to auto-calibrate the pixel-to-micron ratio.
    AVG_RBC_DIAMETER_MICRONS = 7.5 
    
    # Derived Area of an RBC in real life (Area = pi * r^2)
    AVG_RBC_AREA_MICRONS = math.pi * ((AVG_RBC_DIAMETER_MICRONS / 2) ** 2)

    # Standard conversion: Count per Field * 15,000 = Count per Microliter
    HPF_CONVERSION_FACTOR = 15000 

    # =====================================================
    #  GEOMETRIC MORPHOMETRICS (Physics Logic)
    # =====================================================
    
    # Platelets are Discoid (Frisbee shaped), NOT Spherical.
    # The sphere volume formula (4/3 pi r^3) overestimates volume.
    # We apply a correction factor of 0.65 (Oblate Spheroid Approximation).
    DISCOID_SHAPE_FACTOR = 0.65 

    # Medical threshold for "Giant Platelet" (>12 femtoliters)
    GIANT_PLATELET_THRESHOLD_FL = 12.0 

    # =====================================================
    #  ENGINEERING THRESHOLDS (Noise Reduction)
    # =====================================================
    
    # AI Confidence: Ignore detections below 25% probability
    CONFIDENCE_THRESHOLD = 0.25
    
    # Noise Filter: Ignore specs of dust smaller than 20 pixels
    MIN_RBC_AREA_PIXELS = 20
    
    # Safety: Need at least 3 RBCs to trust the auto-calibration
    MIN_RBC_FOR_CALIBRATION = 3 
    
    # Fallback Scale: Approx value for 100x magnification (if no RBCs found)
    DEFAULT_MICRONS_PER_PIXEL = 0.15