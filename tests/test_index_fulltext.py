import pytest

from pytidb import TiDBClient
from pytidb.orm.indexes import FullTextIndex
from pytidb.schema import Field, FullTextField, TableModel

# Fulltext Index


class TestCreateFullTextIndex:
    """Test class for full text index functionality."""

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self, shared_client: TiDBClient):
        """Setup and teardown for each test method."""
        self.client = shared_client
        # Skip tests if not connected to TiDB Serverless
        if not self.client.is_serverless:
            pytest.skip("Currently, Only TiDB Serverless supports full text indexes")
        yield
        self.client = None

    def test_auto_create(self):
        class ChunkFullTextAutoCreate(TableModel):
            __tablename__ = "test_fts_index_auto_create"
            id: int = Field(primary_key=True)
            text: str = FullTextField()

        tbl = self.client.create_table(
            schema=ChunkFullTextAutoCreate, if_exists="overwrite"
        )
        assert tbl.has_fts_index("text")

    def test_auto_with_standard_parser(self):
        class ChunkFullTextAutoWithStandardParser(TableModel):
            __tablename__ = "test_fts_index_auto_with_standard_parser"
            id: int = Field(primary_key=True)
            text: str = FullTextField(index=True, fts_parser="STANDARD")

        tbl = self.client.create_table(
            schema=ChunkFullTextAutoWithStandardParser, if_exists="overwrite"
        )
        assert tbl.has_fts_index("text")

    def test_declare_with_index_cls(self):
        class ChunkFullTextDeclareIndexCls(TableModel):
            __tablename__ = "test_fts_index_declare_index_cls"
            __table_args__ = (FullTextIndex("fts_idx_on_text", "text"),)
            id: int = Field(primary_key=True)
            text: str = FullTextField(index=False)

        tbl = self.client.create_table(
            schema=ChunkFullTextDeclareIndexCls, if_exists="overwrite"
        )
        assert tbl.has_fts_index("text")

    def test_manual_with_table_api(self):
        class ChunkFullTextManualTableApi(TableModel):
            __tablename__ = "test_fts_index_manual_table_api"
            id: int = Field(primary_key=True)
            text: str = FullTextField(index=False)

        tbl = self.client.create_table(
            schema=ChunkFullTextManualTableApi, if_exists="overwrite"
        )
        assert not tbl.has_fts_index("text")
        tbl.create_fts_index("text", name="custom_fts", if_exists="skip")
        assert tbl.has_fts_index("text")
        assert not tbl.has_fts_index("id")

        reopened = self.client.open_table(ChunkFullTextManualTableApi.__tablename__)
        assert reopened is not None
        assert reopened.has_fts_index("text")
        reopened.create_fts_index("text", name="custom_fts", if_exists="skip")

    def test_manual_with_table_api_exist_ok(self):
        class ChunkFullTextManualTableApiExistOk(TableModel):
            __tablename__ = "test_fts_index_manual_table_api_exists"
            id: int = Field(primary_key=True)
            text: str = FullTextField(index=True)  # Create index by declarative API.

        tbl = self.client.create_table(
            schema=ChunkFullTextManualTableApiExistOk, if_exists="overwrite"
        )
        tbl.create_fts_index("text", if_exists="skip")
        assert tbl.has_fts_index("text")
