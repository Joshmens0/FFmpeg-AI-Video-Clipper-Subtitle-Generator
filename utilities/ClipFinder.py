import json
import os
import logging
from typing import Optional

try:
    from openai import OpenAI
except Exception:
    OpenAI = None  # Import guarded so tests can run without OpenAI available

logger = logging.getLogger(__name__)

class ClipFinder:
    def __init__(self, api_key: Optional[str] = None, client: Optional[object] = None):
        """If `client` is provided it will be used (useful for tests). Otherwise, if `api_key` is set, an OpenAI client is created."""
        if client is not None:
            self.client = client
        elif api_key and OpenAI is not None:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None

    def _sanitize_and_validate_clips(self, clips_raw: list, min_dur: float = 15.0, max_dur: float = 60.0) -> list:
        """Enforce schema, clamp durations, remove overlaps, and normalize titles."""
        valid = []
        for item in clips_raw:
            try:
                start = float(item.get('start'))
                end = float(item.get('end'))
                title = str(item.get('title', 'clip')).strip()
                reason = str(item.get('reasoning', ''))
            except Exception:
                logger.debug("Skipping invalid clip item: %s", item)
                continue

            # Basic checks
            if end <= start:
                logger.debug("Skipping clip with end <= start: %s", item)
                continue

            duration = end - start
            # Enforce viral duration boundaries
            if duration < min_dur or duration > max_dur:
                # Try to expand end if possible, else skip
                if duration < min_dur:
                    end = start + min_dur
                    duration = min_dur
                elif duration > max_dur:
                    end = start + max_dur
                    duration = max_dur

            # Normalize title
            safe_title = "".join([c for c in title if c.isalnum() or c in (' ', '-', '_')]).strip()
            if not safe_title:
                safe_title = f"clip_{int(start)}"

            valid.append({
                'start': round(start, 3),
                'end': round(end, 3),
                'title': safe_title,
                'reasoning': reason
            })

        # Remove overlapping segments by simple greedy selection sorted by start
        valid = sorted(valid, key=lambda x: x['start'])
        filtered = []
        last_end = -1
        for c in valid:
            if c['start'] < last_end:
                logger.debug("Skipping overlapping clip: %s", c)
                continue
            filtered.append(c)
            last_end = c['end']

        return filtered

    def find_clips(self, transcript_path: str, model: str = "gpt-4-turbo-preview", min_duration: float = 15.0, max_duration: float = 60.0) -> list:
        """
        Analyzes the transcript to find the most engaging clips.
        Returns a list of dictionaries with 'start', 'end', 'title', and 'reasoning'.
        """
        if not os.path.exists(transcript_path):
            raise FileNotFoundError(f"Transcript file not found: {transcript_path}")

        with open(transcript_path, 'r', encoding='utf-8') as f:
            transcript_data = json.load(f)

        # Extract just the text with timestamps
        full_text_with_timestamps = ""
        if isinstance(transcript_data, dict) and 'segments' in transcript_data:
            for segment in transcript_data['segments']:
                start = segment.get('start')
                end = segment.get('end')
                text = segment.get('text')
                try:
                    full_text_with_timestamps += f"[{float(start):.2f}-{float(end):.2f}] {text}\n"
                except Exception:
                    continue
        elif isinstance(transcript_data, dict) and 'text' in transcript_data:
            full_text_with_timestamps = transcript_data['text']
        elif isinstance(transcript_data, list):
            for item in transcript_data:
                if isinstance(item, dict) and 'text' in item:
                    full_text_with_timestamps += item.get('text', '') + '\n'
        else:
            full_text_with_timestamps = str(transcript_data)[:100000]

        if not full_text_with_timestamps.strip():
            logger.warning("Transcript parsed to empty string; continuing with raw dump")
            full_text_with_timestamps = str(transcript_data)[:100000]

        if not self.client:
            logger.warning("No OpenAI client available for ClipFinder; returning empty clips list")
            return []

        prompt = f"""
You are an expert video editor and social media manager.
Your task is to analyze the following video transcript and identify 3-5 distinct segments that would make viral short-form content (Shorts/Reels/TikToks).

Criteria:
- High energy or emotional impact
- Standalone context
- Strong hook at the beginning
- Duration between {min_duration} and {max_duration} seconds

Return ONLY a JSON array of objects with fields: start (float), end (float), title (string), reasoning (string)

Transcript:
{full_text_with_timestamps}
"""

        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that outputs raw JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.6
            )
        except Exception as e:
            logger.exception("OpenAI call failed in ClipFinder: %s", e)
            return []

        try:
            content = response.choices[0].message.content.strip()
        except Exception:
            # Fallback if object shape differs
            try:
                content = str(response)
            except Exception:
                logger.warning("Unable to read response content from OpenAI client")
                return []

        # Strip common wrappers like ```json
        if content.startswith("```"):
            content = content.strip('`').lstrip('json').strip()

        # Attempt to locate a JSON array inside the content if noise is present
        import re
        m = re.search(r"(\[\s*\{.*\}\s*\])", content, flags=re.S)
        json_text = m.group(1) if m else content

        try:
            clips_raw = json.loads(json_text)
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON from ClipFinder response: %s", json_text[:1000])
            return []

        return self._sanitize_and_validate_clips(clips_raw, min_dur=min_duration, max_dur=max_duration)
