from datetime import datetime, timezone


def utcnow():
    # Naive UTC datetime, so stored values and str() output keep the original format.
    return datetime.now(timezone.utc).replace(tzinfo=None)
