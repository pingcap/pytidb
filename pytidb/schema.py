import json
from typing import TYPE_CHECKING, Any, Literal, Optional, TypedDict

import numpy as np
from pydantic import BaseModel, SerializerFunctionWrapHandler, WrapSerializer
from sqlalchemy import Column, Computed, Index
from sqlmodel import Field, Relationship, SQLModel
from sqlmodel.main import FieldInfo, RelationshipInfo, SQLModelMetaclass

from pytidb.orm.distance_metric import DistanceMetric, validate_distance_metric
from pytidb.orm.indexes import FullTextIndex, VectorIndex, VectorIndexAlgorithm
from pytidb.orm.tiflash_replica import TiFlashReplica
from pytidb.orm.types import TEXT, VECTOR
from pytidb.sql import func

if TYPE_CHECKING:
    from pytidb.embeddings.base import BaseEmbeddingFunction, EmbeddingSourceType


__all__ = [
    "TEXT",
    "VECTOR",
    "BaseModel",
    "Column",
    "ColumnInfo",
    "Computed",
    "DistanceMetric",
    "Field",
    "FieldInfo",
    "FullTextField",
    "FullTextIndex",
    "Index",
    "IndexType",
    "QueryBundle",
    "Relationship",
    "RelationshipInfo",
    "SQLModel",
    "SQLModelMetaclass",
    "TableModel",
    "TableModelMeta",
    "TiFlashReplica",
    "VectorDataType",
    "VectorField",
    "VectorIndex",
    "VectorIndexAlgorithm",
    "func",
    "validate_distance_metric",
]

VectorDataType = list[float]
IndexType = Literal["vector", "fulltext", "scalar"]


class QueryBundle(TypedDict):
    query: Any | None
    query_vector: VectorDataType | None


class ColumnInfo(BaseModel):
    column_name: str
    column_type: str


class TableModelMeta(SQLModelMetaclass):
    def __new__(mcs, name, bases, namespace, **kwargs):
        if name != "TableModel":
            kwargs.setdefault("table", True)
        return super().__new__(mcs, name, bases, namespace, **kwargs)


class TableModel(SQLModel, metaclass=TableModelMeta):
    pass


def _serialize_vector(value: Any, handler: SerializerFunctionWrapHandler):
    # The VECTOR result processor returns NumPy arrays for list-typed fields.
    if isinstance(value, np.ndarray):
        value = value.tolist()
    return handler(value)


def VectorField(
    dimensions: int,
    source_field: str | None = None,
    embed_fn: Optional["BaseEmbeddingFunction"] = None,
    source_type: "EmbeddingSourceType" = "text",
    index: bool | None = None,
    distance_metric: DistanceMetric | str | None = DistanceMetric.COSINE,
    algorithm: VectorIndexAlgorithm | None = "HNSW",
    **kwargs,
):
    # Notice: Currently, only L2 and COSINE distance metrics support indexing.
    distance_metric = validate_distance_metric(distance_metric)
    if index is None:
        if distance_metric in [DistanceMetric.L2, DistanceMetric.COSINE]:
            index = True
        else:
            index = False

    use_server = embed_fn.use_server if embed_fn else False
    if use_server:
        model_name = embed_fn.model_name
        embed_params = {
            **(embed_fn.additional_json_options or {}),
            **kwargs.get("additional_json_options", {}),
        }

        source_column = Column(source_field)
        if embed_params:
            embed_params_str = json.dumps(embed_params)
            embed_sql_function = func.EMBED_TEXT(
                model_name, source_column, embed_params_str
            )
        else:
            embed_sql_function = func.EMBED_TEXT(model_name, source_column)

        default_sa_column = Column(
            VECTOR(dimensions),
            Computed(embed_sql_function, persisted=True),
        )
    else:
        default_sa_column = Column(VECTOR(dimensions))

    sa_column = kwargs.pop("sa_column", default_sa_column)

    field = Field(
        sa_column=sa_column,
        schema_extra={
            "field_type": "vector",
            "dimensions": dimensions,
            # Auto embedding related.
            "embed_fn": embed_fn,
            "source_field": source_field,
            "source_type": source_type,
            "use_server": use_server,
            # Vector index related.
            "skip_index": not index,
            "distance_metric": distance_metric,
            "algorithm": algorithm,
        },
        **kwargs,
    )
    field.metadata.append(WrapSerializer(_serialize_vector))
    return field


def FullTextField(
    index: bool | None = True,
    fts_parser: str | None = "MULTILINGUAL",
    **kwargs,
):
    sa_column = kwargs.pop("sa_column", Column(TEXT))
    return Field(
        sa_column=sa_column,
        schema_extra={
            "field_type": "text",
            # Fulltext index related.
            "skip_index": not index,
            "fts_parser": fts_parser,
        },
        **kwargs,
    )
