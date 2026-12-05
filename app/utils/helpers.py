from datetime import datetime, timedelta, timezone
from tempfile import NamedTemporaryFile
from pathlib import Path
from uuid import UUID, uuid4

def today():
    return datetime.now(timezone(timedelta(hours=5))).date()

def money(value):
    return f"{value:,}".replace(",", " ") + " ₽"

def browser_token(value):
    if value:
        try:
            token = UUID(value)
            if token.version == 4:
                return str(token)
        except ValueError:
            pass
    return str(uuid4())

def save_bytes(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            file.write(contents)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
