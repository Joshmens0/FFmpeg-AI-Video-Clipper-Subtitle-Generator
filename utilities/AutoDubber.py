import subprocess
import os
import logging
from .TimeUtils import TimeUtils
from .SmartCropper import SmartCropper
from .CaptionRenderer import CaptionRenderer

logger = logging.getLogger(__name__)

class VideoCutter:
    def __init__(self, output_dir: str = "./store/clips"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)
            
        self.cropper = SmartCropper()
        self.captioner = CaptionRenderer()

    def cut_video(self, video_path: str, start_time: float, end_time: float, clip_title: str, use_smart_crop: bool = True, add_captions: bool = False, transcript_path: str = None) -> str:
        """
        Cuts a segment from the video and applies enterprise features (Smart Crop, Captions).
        """
        # Ensure unique filename
        base_name = os.path.basename(video_path).rsplit('.', 1)[0]
        safe_title = "".join([c for c in clip_title if c.isalnum() or c in (' ', '-', '_')]).strip().replace(' ', '_')
        
        # 1. Base Cut (Raw 16:9)
        raw_filename = f"{base_name}_{safe_title}_raw.mp4"
        raw_output_path = os.path.join(self.output_dir, raw_filename)
        
        # Check uniqueness for base file
        counter = 1
        while os.path.exists(raw_output_path):
             raw_filename = f"{base_name}_{safe_title}_raw_{counter}.mp4"
             raw_output_path = os.path.join(self.output_dir, raw_filename)
             counter += 1

        ss = str(start_time)
        
        # Use FFmpeg for the initial cut (fast & robust)
        command = [
            'ffmpeg',
            '-y',
            '-i', video_path,
            '-ss', ss,
            '-to', str(end_time),
            '-c:v', 'libx264',
            '-c:a', 'aac',
            '-strict', 'experimental',
            raw_output_path
        ]

        try:
            subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            logger.error("Error cutting raw video: %s", e)
            return None

        current_path = raw_output_path

        # 2. Smart Crop (16:9 -> 9:16)
        if use_smart_crop:
            try:
                cropped_path = current_path.replace("_raw", "_vertical")
                result_path = self.cropper.crop_to_vertical(current_path, cropped_path)
                if result_path:
                    # Clean up intermediate file if desired, or keep it
                    # os.remove(current_path) 
                    current_path = result_path
            except Exception as e:
                 logger.error("Smart crop failed, proceeding with landscape: %s", e)

        # 3. Dynamic Captions
        if add_captions and transcript_path:
            try:
                # We need to slice the transcript to match the cut timing?
                # CaptionRenderer currently expects a full transcript. 
                # Ideally, we should filter the transcript JSON to only include segments in [start, end].
                # For MVP, we pass the full one and CaptionRenderer checks timestamps, BUT
                # since we `cut` the video, the new video starts at 0:00, but transcript timestamps are absolute (e.g. 10:00).
                # We must shift transcript timestamps by `start_time`.
                
                # Create a temporary shifted transcript
                import json
                with open(transcript_path, 'r', encoding='utf-8') as f:
                     data = json.load(f)
                
                shifted_segments = []
                if 'segments' in data:
                    for seg in data['segments']:
                        # Buffer of 0.5s to catch words on the boundary
                        if seg['end'] >= start_time and seg['start'] <= end_time:
                            new_seg = seg.copy()
                            new_seg['start'] = max(0, seg['start'] - start_time)
                            new_seg['end'] = min(end_time - start_time, seg['end'] - start_time)
                            shifted_segments.append(new_seg)
                
                temp_transcript_path = raw_output_path.replace(".mp4", ".json")
                with open(temp_transcript_path, 'w', encoding='utf-8') as f:
                    json.dump({'segments': shifted_segments}, f)
                
                captioned_path = current_path.replace(".mp4", "_captioned.mp4")
                result_path = self.captioner.burn_captions(current_path, temp_transcript_path, captioned_path)
                
                if result_path:
                    current_path = result_path
                    
            except Exception as e:
                logger.error("Captioning failed: %s", e)

        return current_path
