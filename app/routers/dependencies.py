from typing import Annotated
from fastapi import Depends, Request
from sqlalchemy.orm import Session

def session(request: Request):
    with Session(request.app.state.engine) as db:
        yield db

Db = Annotated[Session, Depends(session)]
