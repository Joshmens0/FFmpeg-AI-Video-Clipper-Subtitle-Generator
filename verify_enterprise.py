import sys
import logging

# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("enterprise_verify")

def verify_imports():
    print("Verifying imports...")
    try:
        import mediapipe
        print("[OK] mediapipe imported")
    except ImportError:
        print("[FAIL] mediapipe NOT found. Please run: pip install -r requirements.txt")

    try:
        import moviepy
        print("[OK] moviepy imported")
    except ImportError:
        print("[FAIL] moviepy NOT found. Please run: pip install -r requirements.txt")
        
    try:
        import cv2
        print("[OK] opencv-python imported")
    except ImportError:
        print("[FAIL] opencv-python NOT found. Please run: pip install -r requirements.txt")

def verify_classes():
    print("\nVerifying classes...")
    try:
        from utilities.SmartCropper import SmartCropper
        sc = SmartCropper()
        if sc.detector is None:
             print("[WARNING] SmartCropper initialized but disabled (mediapipe issues).")
        else:
             print("[OK] SmartCropper initialized")
    except Exception as e:
        print(f"[FAIL] SmartCropper failed to init: {e}")

    try:
        from utilities.CaptionRenderer import CaptionRenderer
        cr = CaptionRenderer()
        print("[OK] CaptionRenderer initialized")
    except Exception as e:
        print(f"[FAIL] CaptionRenderer failed to init: {e}")
    
    try:
        from utilities.AutoDubber import VideoCutter
        vc = VideoCutter()
        # Check if sub-components are present
        if hasattr(vc, 'cropper') and hasattr(vc, 'captioner'):
             print("[OK] VideoCutter integrated with Enterprise features")
        else:
             print("[FAIL] VideoCutter missing Enterprise components")
    except Exception as e:
        print(f"[FAIL] VideoCutter failed to init: {e}")

if __name__ == "__main__":
    verify_imports()
    verify_classes()
