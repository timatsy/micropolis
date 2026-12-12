from typing import Annotated

from pydantic import BaseModel, SecretStr, StringConstraints


class Credentials(BaseModel):
    email: Annotated[str, StringConstraints(
        strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )]
    password: SecretStr


class RegisterRequest(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
