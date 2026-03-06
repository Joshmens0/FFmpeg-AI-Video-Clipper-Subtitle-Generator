import os
from utilities.YoutubeDownloader import yt_vid_downloader

class DummyYDL:
    def __init__(self, opts=None):
        pass
    def extract_info(self, url, download=False):
        return {'title': 'Test Video', 'ext': 'mp4'}
    def __enter__(self):
        return self
    def __exit__(self, exc_type, exc, tb):
        return False


def test_download_returns_path(tmp_path, monkeypatch):
    target_dir = tmp_path / "downloads"
    target_dir.mkdir()

    monkeypatch.setattr('utilities.YoutubeDownloader.YoutubeDL', DummyYDL)

    dl = yt_vid_downloader(url='https://youtu.be/fake', download_dir=str(target_dir))
    path = dl.download()

    assert path is not None
    assert path.endswith('.mp4')
    assert os.path.basename(path).startswith('Test Video')


def test_download_handles_failure(monkeypatch, tmp_path):
    class BadYDL(DummyYDL):
        def extract_info(self, url, download=False):
            raise Exception("fail")

    monkeypatch.setattr('utilities.YoutubeDownloader.YoutubeDL', BadYDL)

    dl = yt_vid_downloader(url='https://youtu.be/fake', download_dir=str(tmp_path))
    path = dl.download()
    assert path is None
