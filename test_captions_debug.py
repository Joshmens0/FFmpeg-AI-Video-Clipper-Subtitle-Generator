
from moviepy import TextClip
import os

def test_font(font_name):
    print(f"Testing font: '{font_name}'...")
    try:
        # In MoviePy 2.x (or modern versions), TextClip often needs a size or method
        t = TextClip(text="test", font=font_name, font_size=50, color='white', size=(200, 100))
        t.close()
        print(f"SUCCESS: Works with '{font_name}'")
        return True
    except Exception as e:
        print(f"FAIL: '{font_name}' error: {e}")
        return False

if __name__ == "__main__":
    # Test 1: Standard name
    test_font("Arial")
    
    # Test 2: Absolute path (Windows standard)
    # Check if exists first
    path = "C:/Windows/Fonts/arial.ttf"
    if os.path.exists(path):
        test_font(path)
    else:
        print(f"Skipping path test, {path} not found.")

    # Test 3: Fallback (should exist)
    path_tahoma = "C:/Windows/Fonts/tahoma.ttf"
    if os.path.exists(path_tahoma):
        test_font(path_tahoma)
