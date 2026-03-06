import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from utilities.YoutubeDownloader import yt_vid_downloader
from utilities.AudioExtractor import extract_audio
from utilities.SubGenerator import transcribe_audio
from utilities.ClipFinder import ClipFinder
from utilities.AutoDubber import VideoCutter

# Load environment variables
load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from utilities.LocalFileHandler import LocalFileHandler

# Configure logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("bata_clipper")

app = FastAPI(title="Bata Clipper API")

# Mount Static Files
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/store", StaticFiles(directory="store"), name="store")

def path_to_url(path: str) -> str:
    """Converts a local file path to a server URL."""
    if not path:
        return None
    # Normalize path separators
    path = path.replace("\\", "/")
    # Check if path is within 'store'
    if "/store/" in path:
        # Extract relative path starting from 'store'
        relative_path = path.split("/store/", 1)[1]
        return f"/store/{relative_path}"
    return path

def url_to_path(url: str) -> str:
    """Converts a server URL back to a local file path."""
    if not url:
        return None
    if url.startswith("/store/"):
        # Helper to get absolute path to store
        store_root = os.path.abspath("store")
        relative = url.replace("/store/", "", 1)
        # Handle forward slashes from URL
        relative = relative.replace("/", os.sep)
        return os.path.join(store_root, relative)
    return url

if not API_KEY:
    logger.warning("OPENAI_API_KEY not found in .env file.")

clip_finder = ClipFinder(api_key=API_KEY)
transcriber = transcribe_audio(api_key=API_KEY)
cutter = VideoCutter()
file_handler = LocalFileHandler()

class VideoRequest(BaseModel):
    url: str
    download_only: bool = False
    min_duration: float = 15.0
    max_duration: float = 60.0

class ClipRequest(BaseModel):
    video_path: str
    transcript_path: str = None
    clips: list  # List of dicts with start, end, title

@app.get("/")
async def read_index():
    return FileResponse('static/index.html')

@app.get("/status")
async def status():
    """Simple status endpoint used for health checks and tests."""
    from utilities.SmartCropper import SmartCropper
    from utilities.CaptionRenderer import CaptionRenderer
    
    # Check SmartCrop availability
    cropper = SmartCropper()
    smart_crop_status = "active" if cropper.detector else "fallback_center_crop"
    
    # Check ImageMagick availability via CaptionRenderer check
    try:
        renderer = CaptionRenderer()
        caption_status = "active" if renderer.captions_available else "disabled"
    except Exception:
        caption_status = "error"

    return {
        "status": "Bata Clipper is running",
        "modules": {
            "smart_cropper": smart_crop_status,
            "captions": caption_status
        }
    }

@app.post("/process-video")
def process_video(request: VideoRequest):
    """
    Downloads, extracts audio, transcribes, and finds viral clips.
    """
    try:
        # 1. Download Video
        downloader = yt_vid_downloader(url=request.url)
        video_path = downloader.download()
        if not video_path:
            raise HTTPException(status_code=400, detail="Failed to download video.")
        
        if request.download_only:
             return {
                "message": "Video downloaded successfully",
                "video_path": path_to_url(video_path),
                "original_video_path": video_path,
                "transcript_path": None,
                "viral_clips": []
            }
        
        # 2. Extract Audio
        extractor = extract_audio(video_path=video_path)
        audio_path = extractor.extract()
        if not audio_path:
             raise HTTPException(status_code=500, detail="Failed to extract audio.")

        # 3. Transcribe
        transcript_path = transcriber.transcribe(audio_file_path=audio_path)
        
        # 4. Find Clips
        viral_clips = clip_finder.find_clips(
            transcript_path=transcript_path,
            min_duration=request.min_duration,
            max_duration=request.max_duration
        )
        
        return {
            "message": "Video processed successfully",
            "video_path": path_to_url(video_path),
            "transcript_path": path_to_url(transcript_path),
            "viral_clips": viral_clips,
            "original_video_path": video_path # Keep original for internal use if needed by next step
        }

    except Exception as e:
        logger.exception("Processing failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/process-local-video")
def process_local_video(
    file: UploadFile = File(...),
    min_duration: float = Form(15.0),
    max_duration: float = Form(60.0)
):
    """
    Handles local video file upload and processing.
    """
    try:
        # 1. Save uploaded file
        video_path = file_handler.save_upload(file)
        if not video_path:
            raise HTTPException(status_code=500, detail="Failed to save uploaded file.")
        
        # 2. Extract Audio
        extractor = extract_audio(video_path=video_path)
        audio_path = extractor.extract()
        if not audio_path:
             raise HTTPException(status_code=500, detail="Failed to extract audio.")

        # 3. Transcribe
        transcript_path = transcriber.transcribe(audio_file_path=audio_path)
        
        # 4. Find Clips
        viral_clips = clip_finder.find_clips(
            transcript_path=transcript_path,
            min_duration=min_duration,
            max_duration=max_duration
        )
        
        return {
            "message": "Video processed successfully",
            "video_path": path_to_url(video_path),
            "transcript_path": path_to_url(transcript_path),
            "viral_clips": viral_clips,
            "original_video_path": video_path
        }

    except Exception as e:
        logger.exception("Local processing failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate-clips")
def generate_clips(request: ClipRequest):
    """
    Cuts the video into clips based on provided timestamps.
    """
    generated_files = []
    try:
        # Convert URLs back to paths if needed
        local_video_path = url_to_path(request.video_path)
        local_transcript_path = url_to_path(request.transcript_path)

        for clip in request.clips:
            start = clip.get('start')
            end = clip.get('end')
            title = clip.get('title', 'clip')
            
            output_path = cutter.cut_video(
                video_path=local_video_path,
                start_time=start,
                end_time=end,
                clip_title=title,
                use_smart_crop=True,
                add_captions=True,
                transcript_path=local_transcript_path
            )
            if output_path:
                generated_files.append(path_to_url(output_path))
        
        return {
            "message": f"Generated {len(generated_files)} clips",
            "files": generated_files
        }
    except Exception as e:
        logger.exception("Generation failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="localhost", port=8002)
