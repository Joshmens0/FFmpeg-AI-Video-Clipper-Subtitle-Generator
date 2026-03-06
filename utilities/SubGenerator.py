import os
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

class transcribe_audio:
    def __init__(self, api_key: Optional[str] = None, client: Optional[object] = None):
        """If `client` provided it will be used (useful for tests). Otherwise, if `api_key` is set, an OpenAI client is created."""
        if client is not None:
            self.client = client
        elif api_key and OpenAI is not None:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None

        # create a dir for transcripts if it doesn't exist
        transcript_dir_exists = os.path.exists('./store/transcripts')
        if not transcript_dir_exists:
            os.makedirs('./store/transcripts', exist_ok=True)
            self.transcript_dir = './store/transcripts'
        else:
            self.transcript_dir = './store/transcripts'

    def _serialize_response(self, response_obj):
        # Try common methods to get JSON serializable structure
        if isinstance(response_obj, (dict, list)):
            return response_obj
        if hasattr(response_obj, 'to_dict'):
            return response_obj.to_dict()
        try:
            return json.loads(json.dumps(response_obj, default=lambda o: getattr(o, '__dict__', str(o))))
        except Exception:
            logger.warning("Falling back to stringifying/openai response for transcript")
            return {'response': str(response_obj)}

    def transcribe(self, audio_file_path: str, model: str = "whisper-1") -> str:
        if not self.client:
            raise RuntimeError("No transcription client available. Provide an API key or a client instance.")

        with open(audio_file_path, "rb") as audio_file:
            response = self.client.audio.transcriptions.create(
                file=audio_file,
                model=model,
                response_format="verbose_json",
                timestamp_granularities=["segment"] 
            )

        serial = self._serialize_response(response)
        transcript_output = os.path.join(self.transcript_dir, os.path.basename(audio_file_path).rsplit('.', 1)[0] + '_transcript.json')

        with open(transcript_output, 'w', encoding='utf-8') as f:
            json.dump(serial, f, indent=2, ensure_ascii=False)
        return transcript_output