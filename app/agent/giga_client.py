from functools import lru_cache
from time import sleep

from httpx import ConnectTimeout


@lru_cache(maxsize=1)
def claim_client(credentials):
    from gigachat import GigaChat
    # The SDK caches OAuth tokens and synchronizes refreshes across requests.
    return GigaChat(credentials=credentials, timeout=12)


def call_gigachat(operation, *args, **kwargs):
    # A connection timeout occurs before sending the request. Never replay a
    # potentially completed upload or generation after a read/write failure.
    for attempt in range(3):
        try:
            return operation(*args, **kwargs)
        except ConnectTimeout:
            name = getattr(operation, "__name__", "request")
            print(f"GigaChat {name}: connection timeout ({attempt + 1}/3)", flush=True)
            if attempt == 2:
                raise
            sleep(0.3 * (attempt + 1))


def authorized_client(credentials):
    client = claim_client(credentials)
    call_gigachat(client.get_token)
    return client
