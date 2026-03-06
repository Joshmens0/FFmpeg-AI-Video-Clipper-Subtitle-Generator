
import os
import sys
import shutil
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("diagnostic")

def check_mediapipe():
    print("\n--- Checking Mediapipe ---")
    try:
        import mediapipe as mp
        print(f"Mediapipe version: {mp.__version__}")
        if hasattr(mp, 'solutions'):
            print("mp.solutions is available.")
            if hasattr(mp.solutions, 'face_detection'):
                print("mp.solutions.face_detection is available.")
            else:
                print("ERROR: mp.solutions.face_detection is MISSING.")
        else:
            print("ERROR: mp.solutions is MISSING.")
    except Exception as e:
        print(f"ERROR: Mediapipe check failed: {e}")

def check_ffmpeg():
    print("\n--- Checking FFmpeg ---")
    ffmpeg_path = shutil.which('ffmpeg')
    if ffmpeg_path:
        print(f"FFmpeg found at: {ffmpeg_path}")
    else:
        print("ERROR: FFmpeg NOT found in PATH.")

def check_openai():
    print("\n--- Checking OpenAI ---")
    try:
        import openai
        print(f"OpenAI version: {openai.__version__}")
    except ImportError:
        print("ERROR: OpenAI library not installed.")

def check_env():
    print("\n--- Checking Environment ---")
    try:
        from dotenv import load_dotenv
        load_dotenv()
        key = os.getenv("OPENAI_API_KEY")
        if key:
            print("OPENAI_API_KEY is SET.")
            if key.startswith("sk-"):
                print("Key format looks correct (starts with sk-).")
            else:
                print("Warning: Key does not start with sk-.")
        else:
            print("ERROR: OPENAI_API_KEY is NOT SET.")
    except ImportError:
        print("python-dotenv not installed.")

if __name__ == "__main__":
    check_env()
    check_mediapipe()
    check_ffmpeg()
    check_openai()
