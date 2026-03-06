from yt_dlp import YoutubeDL
import os
import logging
import re

logger = logging.getLogger(__name__)

class yt_vid_downloader:
    def __init__(self, url: str, title: str = None, download_dir: str = './store/downloads'):
        self.url = url
        self.title = title
        self.download_dir = download_dir
        os.makedirs(self.download_dir, exist_ok=True)

    def _safe_filename(self, name: str) -> str:
        name = name.strip()
        # Replace characters unsafe for filesystem
        name = re.sub(r'[\\/:*?"<>|]+', '_', name)
        return name

    def download(self):
        # Use yt_dlp to download and return the full path to the file or None
        ydl_opts = {
            # Use title and id to ensure uniqueness and readability
            'outtmpl': os.path.join(self.download_dir, '%(title)s [%(id)s].%(ext)s'),
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'merge_output_format': 'mp4',
            'noplaylist': True,
            'quiet': False, # Changed to False for better debug visibility if needed, or keep True if user prefers silence
            'no_warnings': True,
            'restrictfilenames': True,  # Force ASCII only filenames to avoid encoding issues
            # 'overwrites': False, # Optional: don't re-download if exists
        }
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                
                # Robustly determine the actual file path
                if 'requested_downloads' in info:
                    # 'requested_downloads' triggers when actual download/merge happens
                    for d in info['requested_downloads']:
                        fp = d.get('filepath')
                        if fp and os.path.exists(fp):
                            logger.info(f"Download successful: {fp}")
                            return fp
                
                # Fallback: prepare_filename usually works if no merging was needed or file already existed
                filename = ydl.prepare_filename(info)
                if os.path.exists(filename):
                     logger.info(f"Download successful (existing/direct): {filename}")
                     return filename
                
                # Last resort check for mp4 if merged
                base, ext = os.path.splitext(filename)
                possible_mp4 = base + ".mp4"
                if os.path.exists(possible_mp4):
                    logger.info(f"Download successful (merged mp4): {possible_mp4}")
                    return possible_mp4
                
                logger.error(f"Could not locate downloaded file. Expected: {filename}")
                return None
        except Exception as e:
            logger.exception("Failed to download video: %s", e)
            return None