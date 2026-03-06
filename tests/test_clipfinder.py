import json
import tempfile
import os

from utilities.ClipFinder import ClipFinder

class DummyResponse:
    def __init__(self, content):
        class Choice:
            def __init__(self, content):
                self.message = type('M', (), {'content': content})()
        self.choices = [Choice(content)]

class DummyClient:
    def __init__(self, content):
        self.content = content
        self.chat = type('C', (), {'completions': type('X', (), {'create': lambda *a, **k: DummyResponse(self.content)})()})()


def test_find_clips_parses_json(tmp_path, monkeypatch):
    # Prepare a fake transcript file
    transcript = {'segments': [{'start': 0.0, 'end': 1.0, 'text': 'hello world'}]}
    p = tmp_path / "transcript.json"
    p.write_text(json.dumps(transcript))

    # Create a ClipFinder and inject a dummy OpenAI client that returns valid JSON
    clips_json = json.dumps([{"start": 0.0, "end": 1.0, "title": "Hello", "reasoning": "Short and snappy"}])
    cf = ClipFinder(api_key=None)
    monkeypatch.setattr(cf, 'client', DummyClient(clips_json))

    results = cf.find_clips(str(p))
    assert isinstance(results, list)
    assert results[0]['title'] == 'Hello'


def test_find_clips_handles_non_json(tmp_path, monkeypatch):
    transcript = {'segments': [{'start': 0.0, 'end': 1.0, 'text': 'hello world'}]}
    p = tmp_path / "transcript.json"
    p.write_text(json.dumps(transcript))

    cf = ClipFinder(api_key=None)
    # Return non-json content
    monkeypatch.setattr(cf, 'client', DummyClient("I'm not JSON"))

    results = cf.find_clips(str(p))
    assert results == []
