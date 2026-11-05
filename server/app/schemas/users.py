"""User accounts."""

from pydantic import BaseModel


class UserOut(BaseModel):
    id: int
    username: str
    online: bool = False
