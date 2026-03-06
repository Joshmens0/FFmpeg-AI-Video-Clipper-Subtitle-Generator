
import logging
import sys
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_modules")

def test_smart_cropper():
    print("\n--- Testing SmartCropper ---")
    try:
        from utilities.SmartCropper import SmartCropper
        cropper = SmartCropper()
        if cropper.detector:
            print("SUCCESS: SmartCropper initialized WITH face detection.")
        else:
            print("SUCCESS: SmartCropper initialized in FALLBACK mode (center crop).")
    except Exception as e:
        print(f"FAIL: SmartCropper crashed on init: {e}")

def test_caption_renderer():
    print("\n--- Testing CaptionRenderer ---")
    try:
        from utilities.CaptionRenderer import CaptionRenderer
        renderer = CaptionRenderer()
        if renderer.captions_available:
            print(f"SUCCESS: CaptionRenderer initialized. Captions AVAILABLE.")
        else:
            print("SUCCESS: CaptionRenderer initialized in PASSTHROUGH mode (no captions).")
    except Exception as e:
        print(f"FAIL: CaptionRenderer crashed on init: {e}")

if __name__ == "__main__":
    # Ensure we can import from current dir
    sys.path.append(os.getcwd())
    test_smart_cropper()
    test_caption_renderer()
