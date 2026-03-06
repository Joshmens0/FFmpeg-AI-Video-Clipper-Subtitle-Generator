import os
import shutil
import logging
from fastapi import UploadFile

logger = logging.getLogger(__name__)

class LocalFileHandler:
    def __init__(self, upload_dir: str = './store/uploads'):
        self.upload_dir = os.path.abspath(upload_dir)
        os.makedirs(self.upload_dir, exist_ok=True)

    def save_upload(self, file: UploadFile) -> str:
        """Saves an uploaded file to the upload directory and returns the absolute path."""
        try:
            # Use original filename, maybe sanitize it if needed, but for now trust FastAPI slightly or add basic sanitization
            filename = os.path.basename(file.filename)
            file_path = os.path.join(self.upload_dir, filename)
            
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            logger.info(f"File uploaded successfully: {file_path}")
            return file_path
        except Exception as e:
            logger.error(f"Failed to save uploaded file: {e}")
            return None
