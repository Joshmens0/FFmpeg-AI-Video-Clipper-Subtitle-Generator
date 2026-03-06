import subprocess
import os
import shutil
from utilities.AudioExtractor import extract_audio


def test_extract_audio_ffmpeg_missing(monkeypatch, tmp_path):
    video = tmp_path / "video.mp4"
    video.write_text("fake")

    monkeypatch.setattr('utilities.AudioExtractor.shutil.which', lambda x: None)

    extractor = extract_audio(str(video), audio_dir=str(tmp_path))
    out = extractor.extract()
    assert out is None


def test_extract_audio_success(monkeypatch, tmp_path):
    video = tmp_path / "video.mp4"
    video.write_text("fake")

    def fake_run(cmd, check, stdout, stderr, timeout):
        class C: pass
        return C()

    monkeypatch.setattr('utilities.AudioExtractor.subprocess.run', fake_run)
    monkeypatch.setattr('utilities.AudioExtractor.shutil.which', lambda x: 'ffmpeg')

    extractor = extract_audio(str(video), audio_dir=str(tmp_path))
    out = extractor.extract()
    assert out is not None
    assert out.endswith('.mp3')
    # file isn't actually created during test (since we don't call real ffmpeg), but name is returned
