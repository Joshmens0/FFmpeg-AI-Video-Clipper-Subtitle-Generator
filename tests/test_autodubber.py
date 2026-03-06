import subprocess
from utilities.AutoDubber import VideoCutter

class DummyCompleted:
    pass


def test_cut_video_success(monkeypatch, tmp_path):
    # Create fake video path
    video = tmp_path / "video.mp4"
    video.write_text("fake")

    cutter = VideoCutter(output_dir=str(tmp_path))

    def fake_run(cmd, check, stdout, stderr):
        return DummyCompleted()

    monkeypatch.setattr('subprocess.run', fake_run)

    out = cutter.cut_video(str(video), 0, 1, 'test')
    assert out is not None
    assert out.endswith('.mp4')


def test_cut_video_failure(monkeypatch, tmp_path):
    video = tmp_path / "video.mp4"
    video.write_text("fake")

    cutter = VideoCutter(output_dir=str(tmp_path))

    def fake_run_raise(cmd, check, stdout, stderr):
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr('subprocess.run', fake_run_raise)

    out = cutter.cut_video(str(video), 0, 1, 'test')
    assert out is None
