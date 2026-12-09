from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    from sqlalchemy.engine import Connection, Engine, MockConnection


_CreateDropBind = Union["Engine", "Connection", "MockConnection"]
