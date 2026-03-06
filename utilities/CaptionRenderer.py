from moviepy import VideoFileClip, TextClip, CompositeVideoClip
import json
import os
import logging

logger = logging.getLogger(__name__)

class CaptionRenderer:
    def __init__(self, font: str = "Arial-Bold", font_size: int = 70, color: str = 'yellow', stroke_color: str = 'black', stroke_width: int = 4):
        # Resolve font path for Windows resilience
        if os.name == 'nt' and "Arial" in font:
            # Fallback to standard Windows Arial if generic name given
            potential_path = "C:/Windows/Fonts/arial.ttf"
            if os.path.exists(potential_path):
                font = potential_path
            # Could add more fallbacks or logic here
        
        self.font = font
        self.font_size = font_size
        self.color = color
        self.stroke_color = stroke_color
        self.stroke_width = stroke_width
        
        # functional check for ImageMagick/TextClip
        self.captions_available = False
        try:
             # Test with configured font
             t = TextClip(txt="test", font=self.font, fontsize=10, color='white')
             t.close()
             self.captions_available = True
        except Exception as e:
             logger.warning(f"ImageMagick/TextClip check failed: {e}. Captions DISABLED.")
             self.captions_available = False

    def burn_captions(self, video_path: str, transcript_path: str, output_path: str = None) -> str:
        """
        Overlays subtitles from the transcript onto the video.
        """
        if not self.captions_available:
             logger.warning("Captions are disabled due to missing ImageMagick/configuration.")
             return video_path
             
        if not os.path.exists(video_path):
            logger.error("Video path not found: %s", video_path)
            return None
            
        if not os.path.exists(transcript_path):
            logger.error("Transcript path not found: %s", transcript_path)
            return None
        
        if not output_path:
            output_path = video_path.replace(".mp4", "_captioned.mp4")

        try:
            # Load transcript
            with open(transcript_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract segments
            segments = []
            if 'segments' in data:
                segments = data['segments']
            elif 'text' in data:
                 # If flat text, we can't do timed captions. Return original.
                 logger.warning("Transcript is flat text, cannot render timed captions.")
                 return video_path
            
            clip = VideoFileClip(video_path)
            video_width, video_height = clip.size
            
            subtitle_clips = []
            
            # Try creating a dummy TextClip to test ImageMagick
            try:
                test_clip = TextClip(txt="test", font=self.font)
                test_clip.close()
            except Exception as e:
                logger.warning("ImageMagick check failed. Captions will be DISABLED. Error: %s", e)
                # Return original video as fallback
                return video_path

            for segment in segments:
                start = segment.get('start')
                end = segment.get('end')
                text = segment.get('text', '').strip()
                
                if not text:
                    continue
                
                # Check bounds against video duration to avoid errors
                if start > clip.duration:
                    continue
                
                duration = end - start
                
                # Create TextClip
                # Note: 'method'='caption' automatically wraps text.
                # size=(width, None) lets height auto-expand
                try:
                    txt_clip = TextClip(
                        txt=text,
                        font=self.font,
                        fontsize=self.font_size,
                        color=self.color,
                        stroke_color=self.stroke_color,
                        stroke_width=self.stroke_width,
                        method='caption',
                        size=(int(video_width * 0.8), None),
                        align='center'
                    )
                    
                    # Position: Bottom center (around 80% down)
                    txt_clip = txt_clip.with_position(('center', 0.75), relative=True).with_start(start).with_duration(duration)
                    subtitle_clips.append(txt_clip)
                    
                except Exception as e:
                    logger.warning("Failed to create TextClip for segment '%s': %s", text, e)
                    continue

            # Composition
            if subtitle_clips:
                final_video = CompositeVideoClip([clip] + subtitle_clips)
                final_video.write_videofile(output_path, codec="libx264", audio_codec="aac", logger=None)
                return output_path
            else:
                logger.info("No subtitle clips generated. Returning original.")
                return video_path

        except Exception as e:
            logger.exception("Caption rendering failed: %s", e)
            return video_path
