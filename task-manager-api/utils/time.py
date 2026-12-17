from datetime import datetime, timezone


def utcnow():
    """Data e hora em UTC sem fuso, no mesmo formato já gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
