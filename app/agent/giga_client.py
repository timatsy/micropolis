from functools import lru_cache

from httpx import ConnectTimeout


@lru_cache(maxsize=1)
def claim_client(credentials):
    from gigachat import GigaChat
    # The SDK caches OAuth tokens and synchronizes refreshes across requests.
    return GigaChat(credentials=credentials, timeout=12)


def authorized_client(credentials):
    client = claim_client(credentials)
    try:
        client.get_token()
    except ConnectTimeout:
        client.get_token()
    return client
