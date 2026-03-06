
class TimeUtils:
    @staticmethod
    def seconds_to_ffmpeg_fmt(seconds: float) -> str:
        """
        Converts seconds to HH:MM:SS.mmm format.
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

    @staticmethod
    def seconds_to_srt_time_format(seconds: float) -> str:
        """
        Converts seconds to HH:MM:SS,mmm format for SRT subtitles.
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
