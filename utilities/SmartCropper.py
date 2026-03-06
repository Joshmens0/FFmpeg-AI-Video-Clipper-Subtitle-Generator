import cv2
import numpy as np
import os
from moviepy import VideoFileClip
import logging

logger = logging.getLogger(__name__)

# Try to import mediapipe, but don't crash if it fails or is partial
try:
    import mediapipe as mp
    if hasattr(mp, 'solutions') and hasattr(mp.solutions, 'face_detection'):
        mp_face_detection = mp.solutions.face_detection
        HAVE_MEDIAPIPE = True
    else:
        logger.warning("Mediapipe found but mp.solutions.face_detection is missing. Smart cropping will be disabled.")
        HAVE_MEDIAPIPE = False
except ImportError:
    logger.warning("Mediapipe not installed. Smart cropping will be disabled.")
    HAVE_MEDIAPIPE = False
except Exception as e:
    logger.warning(f"Error importing mediapipe: {e}. Smart cropping will be disabled.")
    HAVE_MEDIAPIPE = False

class SmartCropper:
    def __init__(self):
        self.detector = None
        if HAVE_MEDIAPIPE:
            try:
                self.detector = mp_face_detection.FaceDetection(model_selection=1, min_detection_confidence=0.6)
            except Exception as e:
                logger.error(f"Failed to initialize FaceDetection: {e}")
                self.detector = None

    def crop_to_vertical(self, video_path: str, output_path: str = None) -> str:
        """
        Converts a landscape video to 9:16 vertical video.
        Uses face detection if available, otherwise defaults to center crop.
        """
        if not os.path.exists(video_path):
            logger.error("Video path does not exist: %s", video_path)
            return None

        if not output_path:
            output_path = video_path.replace(".mp4", "_vertical.mp4")

        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                logger.error("Could not open video: %s", video_path)
                return None
                
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()

            # Target dimensions (9:16)
            target_ratio = 9/16
            target_width = int(height * target_ratio)
            
            # If original is already vertical or close, return original or simple resize
            if width / height <= target_ratio:
                 logger.info("Video is already vertical or narrower needed.")
                 # For MVP, just return the original path effectively skipping crop
                 # Or we could force consistent 9:16, but let's keep it simple.
                 return video_path
            
            median_cx = width // 2 # Default to center
            
            # Attempt Smart Detection
            if self.detector:
                try:
                    face_centers = []
                    cap = cv2.VideoCapture(video_path)
                    sample_rate = 10 
                    
                    for i in range(0, total_frames, sample_rate):
                        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                        success, image = cap.read()
                        if not success:
                            break
                        
                        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                        results = self.detector.process(image)
                        
                        cx = width // 2
                        if results.detections:
                            # Pick the largest face
                            largest_face = max(results.detections, key=lambda d: d.location_data.relative_bounding_box.width * d.location_data.relative_bounding_box.height)
                            bbox = largest_face.location_data.relative_bounding_box
                            cx = int((bbox.xmin + bbox.width / 2) * width)
                            face_centers.append(cx)
                        # If no face, we don't append, effectively ignoring that frame
                        
                    cap.release()
                    
                    if face_centers:
                        # Use median to avoid jitter/outliers
                        median_cx = int(np.median(face_centers))
                        logger.info(f"Smart crop calculated center at x={median_cx}")
                    else:
                        logger.info("No faces detected, falling back to center.")
                        
                except Exception as e:
                    logger.error(f"Smart analysis loop failed: {e}. Using center crop.")
            
            # Calculate crop box
            x1 = max(0, median_cx - target_width // 2)
            x2 = x1 + target_width
            
            # Adjust bounds
            if x2 > width:
                x2 = width
                x1 = x2 - target_width
            if x1 < 0:
                x1 = 0
                x2 = target_width

            # Apply crop using MoviePy
            clip = VideoFileClip(video_path)
            cropped_clip = clip.cropped(x1=x1, y1=0, x2=x2, y2=height)
            
            # Write file
            cropped_clip.write_videofile(output_path, codec="libx264", audio_codec="aac", logger=None)
            
            return output_path

        except Exception as e:
            logger.exception("Smart Crop failed: %s", e)
            return None
