import json
from utilities.ClipFinder import ClipFinder

def test_clip_sanitization_enforces_duration(tmp_path, monkeypatch):
    transcript = {'segments': [{'start': 0.0, 'end': 1.0, 'text': 'hello world'}]}
    p = tmp_path / "transcript.json"
    p.write_text(json.dumps(transcript))

    # Make a fake client returning a clip with short duration
    class DummyResponse:
        class Choice:
            def __init__(self, content):
                self.message = type('M', (), {'content': content})()
        def __init__(self, content):
            self.choices = [DummyResponse.Choice(content)]

    small_clip = json.dumps([{"start": 0.0, "end": 1.0, "title": "Short", "reasoning": "too short"}])
    cf = ClipFinder(api_key=None)
    monkeypatch.setattr(cf, 'client', type('C', (), {'chat': type('X', (), {'completions': type('Y', (), {'create': lambda *a, **k: DummyResponse(small_clip)})()})()})())

    clips = cf.find_clips(str(p))
    assert clips
    assert clips[0]['end'] - clips[0]['start'] >= 15.0


def test_clip_overlap_removed(tmp_path, monkeypatch):
    transcript = {'segments': [{'start': 0.0, 'end': 10.0, 'text': 'a lot'}]}
    p = tmp_path / "transcript.json"
    p.write_text(json.dumps(transcript))

    overlapping = json.dumps([
        {"start": 0.0, "end": 20.0, "title": "A", "reasoning": "A"},
        {"start": 10.0, "end": 40.0, "title": "B", "reasoning": "B"}
    ])

    cf = ClipFinder(api_key=None)
    monkeypatch.setattr(cf, 'client', type('C', (), {'chat': type('X', (), {'completions': type('Y', (), {'create': lambda *a, **k: type('R', (), {'choices':[type('Z', (), {'message': type('M', (), {'content': overlapping})()})()]})()})()})()})())

    result = cf.find_clips(str(p))
    # They should be non-overlapping and sorted
    assert len(result) <= 2
    for i in range(1, len(result)):
        assert result[i]['start'] >= result[i-1]['end']
