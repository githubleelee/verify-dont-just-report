class CaptionReadError(Exception):
    """Base class for errors raised while reading captions."""


class CaptionReadTimingError(CaptionReadError):
    """Raised when a caption has an invalid start or end time."""
