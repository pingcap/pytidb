from abc import ABC, abstractmethod

from pydantic import BaseModel, Field
from sqlalchemy import Result


class SQLExecuteResult(BaseModel):
    rowcount: int = Field(0)
    success: bool = Field(False)
    message: str | None = Field(None)


class QueryResult(ABC):
    @abstractmethod
    def to_list(self) -> list[dict]:
        pass

    @abstractmethod
    def to_pydantic(self) -> list[BaseModel]:
        pass

    @abstractmethod
    def to_pandas(self):
        pass


class SQLModelQueryResult(QueryResult):
    def __init__(self, data: list[BaseModel]):
        self._data = data

    def to_list(self) -> list[dict]:
        return [item.model_dump() for item in self._data]

    def to_pydantic(self) -> list[BaseModel]:
        return self._data

    def to_pandas(self):
        try:
            import pandas as pd
        except ImportError as exc:
            raise ImportError(
                "Failed to import pandas, please install it with `pip install pandas`"
            ) from exc
        data = [item.model_dump() for item in self._data]
        return pd.DataFrame(data)


class SQLQueryResult(QueryResult):
    _result: Result

    def __init__(self, result):
        self._result = result

    def scalar(self):
        return self._result.scalar()

    def one(self):
        return self._result.one()

    def to_rows(self):
        return self._result.fetchall()

    def to_pandas(self):
        try:
            import pandas as pd
        except ImportError as exc:
            raise ImportError(
                "Failed to import pandas, please install it with `pip install pandas`"
            ) from exc
        keys = self._result.keys()
        rows = self._result.fetchall()
        return pd.DataFrame(rows, columns=keys)

    def to_list(self) -> list[dict]:
        keys = self._result.keys()
        rows = self._result.fetchall()
        return [dict(zip(keys, row)) for row in rows]

    def to_pydantic(self, model: type[BaseModel]) -> list[BaseModel]:
        items = self.to_list()
        return [model.model_validate(item) for item in items]
