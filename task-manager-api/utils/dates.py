from datetime import datetime, timezone


def utcnow():
    # Naive UTC datetime, so stored values and str() output have no timezone suffix.
    return datetime.now(timezone.utc).replace(tzinfo=None)
