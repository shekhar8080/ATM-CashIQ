from typing import Any
from pydantic import BaseModel
class Page(BaseModel):
    items: list[dict[str, Any]]
    limit: int
    offset: int
    returned: int
