import subprocess
import os
import shutil
import logging
import time

logger = logging.getLogger(__name__)

class extract_audio:
    def __init__(self, video_path: str, audio_dir: str = './store/audios'):
        self.video_path = os.path.abspath(video_path)
        self.audio_dir = os.path.abspath(audio_dir)
        os.makedirs(self.audio_dir, exist_ok=True)

    def _ffmpeg_available(self) -> bool:
        return shutil.which('ffmpeg') is not None

    def extract(self, tries: int = 2, timeout: int = 60) -> str:
        if not self._ffmpeg_available():
            logger.error("ffmpeg not found in PATH.")
            return None

        if not os.path.exists(self.video_path):
            logger.error(f"Video file not found: {self.video_path}")
            return None

        # Naming: video_name_audio.mp3
        base_name = os.path.splitext(os.path.basename(self.video_path))[0]
        audio_filename = f"{base_name}_audio.mp3"
        audio_output_path = os.path.join(self.audio_dir, audio_filename)

        # Handle duplicates if needed, or just overwrite since it's deterministic based on video?
        # User request implies specific naming. Let's allowing overwriting or unique-ifying if specific request.
        # But usually distinct videos should have distinct names. 
        # If I strictly follow "video name_audio", I should probably overwrite or just ensure it matches.
        
        command = [
            'ffmpeg',
            '-y', # Overwrite always
            '-i', self.video_path,
            '-vn',
            '-acodec', 'mp3',
            '-ab', '192k',
            audio_output_path
        ]

        attempt = 0
        while attempt < tries:
            attempt += 1
            try:
                subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
                return audio_output_path
            except subprocess.CalledProcessError as e:
                logger.error(f"Audio extraction failed (attempt {attempt}): {e}")
                if attempt >= tries:
                    return None
            except subprocess.TimeoutExpired:
                logger.error(f"ffmpeg timed out (attempt {attempt})")
                if attempt >= tries:
                    return None
        return None
