import json
import logging
import warnings
from typing import Any

import numpy as np

from pytidb import TiDBClient
from pytidb.schema import Field, TableModel, VectorField

logger = logging.getLogger(__name__)


def test_vector_field_serialization():
    class VectorRecord(TableModel):
        __tablename__ = "test_vector_field_serialization"
        id: int = Field(primary_key=True)
        embedding: list[float] | None = VectorField(dimensions=2, index=False)

    vector = np.array([0.25, -0.5], dtype=np.float32)
    record = VectorRecord(id=1, embedding=vector)
    expected = {"id": 1, "embedding": [0.25, -0.5]}
    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        assert record.model_dump() == expected
        assert json.loads(record.model_dump_json()) == expected
    assert record.embedding is vector

    record.embedding = [1.0, 2.0]
    assert record.model_dump()["embedding"] == [1.0, 2.0]
    record.embedding = None
    assert record.model_dump()["embedding"] is None


def test_table_crud(shared_client):
    class Chunk(TableModel, table=True):
        __tablename__ = "test_table_crud"
        id: int = Field(primary_key=True)
        text: str = Field(max_length=20)
        text_vec: Any = VectorField(dimensions=3, index=False)

    tbl = shared_client.create_table(schema=Chunk, if_exists="overwrite")

    # CREATE
    tbl.insert(Chunk(id=1, text="foo", text_vec=[1, 2, 3]))
    tbl.bulk_insert(
        [
            Chunk(id=2, text="bar", text_vec=[4, 5, 6]),
            Chunk(id=3, text="biz", text_vec=[7, 8, 9]),
        ]
    )

    # RETRIEVE
    c = tbl.get(1)
    assert np.array_equal(c.text_vec, [1, 2, 3])

    # UPDATE
    tbl.update(
        values={
            "text": "fooooooo",
            "text_vec": [3, 6, 9],
        },
        filters={"text": "foo"},
    )
    c = tbl.get(1)
    assert c.text == "fooooooo"
    assert np.array_equal(c.text_vec, [3, 6, 9])

    # DELETE
    tbl.delete(filters={"id": {"$in": [1, 2]}})
    assert tbl.rows() == 1

    # Columns
    columns = tbl.columns()
    assert len(columns) == 3
    assert columns[0].column_name == "id"
    assert columns[1].column_name == "text"
    assert columns[2].column_name == "text_vec"

    # Truncate
    tbl.truncate()
    assert tbl.rows() == 0


def test_table_query(shared_client):
    class Chunk(TableModel):
        __tablename__ = "test_table_query"
        id: int = Field(primary_key=True)
        text: str = Field(max_length=20)
        text_vec: Any = VectorField(dimensions=3, index=False)

    tbl = shared_client.create_table(schema=Chunk, if_exists="overwrite")

    tbl.insert(Chunk(id=1, text="foo", text_vec=[1, 2, 3]))
    tbl.insert(Chunk(id=2, text="bar", text_vec=[4, 5, 6]))
    tbl.insert(Chunk(id=3, text="biz", text_vec=[7, 8, 9]))

    # Pagination

    result = tbl.query(limit=1, order_by="id")
    assert len(result.to_list()) == 1

    result = tbl.query(limit=1, offset=1, order_by="id")
    assert len(result.to_list()) == 1
    assert result.to_list()[0]["id"] == 2

    # ORDER BY

    result = tbl.query(order_by="id", limit=1)
    assert result.to_list()[0]["id"] == 1

    result = tbl.query(order_by={"id": "desc"}, limit=1)
    assert result.to_list()[0]["id"] == 3

    result = tbl.query(order_by={"id": "asc"}, limit=1)
    assert result.to_list()[0]["id"] == 1

    # To pydantic

    result = tbl.query(order_by="id", limit=1)
    chunks = result.to_pydantic()
    assert len(chunks) == 1
    assert chunks[0].id == 1
    assert chunks[0].text == "foo"
    assert np.array_equal(chunks[0].text_vec, [1, 2, 3])

    # To pandas

    result = tbl.query(order_by="id", limit=1)
    chunks = result.to_pandas()
    assert len(chunks) == 1
    assert chunks.iloc[0]["id"] == 1
    assert chunks.iloc[0]["text"] == "foo"
    assert np.array_equal(chunks.iloc[0]["text_vec"], [1, 2, 3])

    # To list

    result = tbl.query(order_by="id", limit=1)
    chunks = result.to_list()
    assert len(chunks) == 1
    assert chunks[0]["id"] == 1
    assert chunks[0]["text"] == "foo"
    assert np.array_equal(chunks[0]["text_vec"], [1, 2, 3])


def test_table_save(shared_client: TiDBClient):
    class RecordForSaveData(TableModel):
        __tablename__ = "test_table_save"
        id: int = Field(primary_key=True)
        text: str = Field()
        text_vec: list[float] | None = VectorField(dimensions=3)
        user_id: int = Field()

    Record = RecordForSaveData

    tbl = shared_client.create_table(schema=Record, if_exists="overwrite")

    # Test save - insert new record
    new_record = Record(id=1, text="hello world", user_id=1)
    saved_record = tbl.save(new_record)
    assert saved_record.id == 1
    assert saved_record.text == "hello world"

    # Test save - update existing record
    updated_record = Record(id=1, text="hello updated", user_id=1)
    saved_record = tbl.save(updated_record)
    assert saved_record.id == 1
    assert saved_record.text == "hello updated"

    # Test save with dict
    dict_record = {"id": 2, "text": "dict insert", "user_id": 2}
    saved_dict = tbl.save(dict_record)
    assert saved_dict.id == 2
    assert saved_dict.text == "dict insert"

    # Test save update with dict
    dict_update = {"id": 2, "text": "dict updated", "user_id": 2}
    saved_dict = tbl.save(dict_update)
    assert saved_dict.id == 2
    assert saved_dict.text == "dict updated"
