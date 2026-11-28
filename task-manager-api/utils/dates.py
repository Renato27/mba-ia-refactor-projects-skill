from datetime import datetime, timezone


def utcnow():
    # Naive UTC: keeps the stored and serialized format identical to the former datetime.utcnow().
    return datetime.now(timezone.utc).replace(tzinfo=None)
