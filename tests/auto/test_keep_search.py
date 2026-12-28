import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from database import Base
from models.keep import KeepSearchDoc
from services.keep_search import delete_doc, index_doc, search
from services.keep_storage import KeepNotFound
from services.keep_sync import KeepBadRequest


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


async def test_index_search_replace_delete_and_isolation(db):
    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="one", doc={
        "title": "Alpha", "nested": {"words": ["blue", 7]}, "flag": True,
    })
    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="two", doc={
        "title": "alpha alpha", "nested": ["blue", 3], "secret-key": "hidden",
    })
    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="three", doc={
        "title": "alpha red", "nested": {"words": ["blue"]},
    })
    await index_doc(db, tenant_id="tenant-b", app_name="notes", doc_id="other", doc={
        "title": "alpha blue",
    })
    await index_doc(db, tenant_id="tenant-a", app_name="other", doc_id="other", doc={
        "title": "alpha blue",
    })

    result = await search(db, tenant_id="tenant-a", app_name="notes", q="ALPHA BLUE")
    assert [hit["doc_id"] for hit in result["hits"]] == ["two", "one", "three"]
    assert result["hits"][0]["score"] == 3
    assert await search(db, tenant_id="tenant-b", app_name="notes", q="alpha") == {
        "hits": [{"doc_id": "other", "score": 1, "doc": {"title": "alpha blue"}}],
        "count": 1,
    }
    assert (await search(db, tenant_id="tenant-a", app_name="other", q="alpha"))["count"] == 1

    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="one", doc={"title": "green"})
    assert (await search(db, tenant_id="tenant-a", app_name="notes", q="blue"))["count"] == 2
    assert (await search(db, tenant_id="tenant-a", app_name="notes", q="green"))["count"] == 1
    assert (await search(db, tenant_id="tenant-a", app_name="notes", q="7"))["count"] == 0
    await delete_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="one")
    with pytest.raises(KeepNotFound):
        await delete_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="one")


async def test_literals_keys_bools_and_bad_requests(db):
    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="underscore", doc={
        "key-name": "a_b", "bool": True,
    })
    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="percent", doc={"value": "axb"})
    assert (await search(db, tenant_id="tenant-a", app_name="notes", q="a_b"))["count"] == 1
    with pytest.raises(KeepBadRequest):
        await search(db, tenant_id="tenant-a", app_name="notes", q="%")
    assert (await search(db, tenant_id="tenant-a", app_name="notes", q="bool"))["count"] == 0
    assert (await search(db, tenant_id="tenant-a", app_name="notes", q="key-name"))["count"] == 0
    for query in ("!!!", ""):
        with pytest.raises(KeepBadRequest):
            await search(db, tenant_id="tenant-a", app_name="notes", q=query)
    for limit in (0, 101):
        with pytest.raises(KeepBadRequest):
            await search(db, tenant_id="tenant-a", app_name="notes", q="a", limit=limit)
    with pytest.raises(KeepBadRequest):
        await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="big", doc={"x": "x" * 65530})


async def test_search_docs_count_toward_the_quota(db, monkeypatch):
    from config import get_settings
    from services.keep_storage import KeepQuotaExceeded, tenant_usage
    monkeypatch.setattr(get_settings(), "keep_storage_quota_bytes", 200)
    await index_doc(db, tenant_id="t", app_name="notes", doc_id="one", doc={"title": "a" * 40})
    used = (await tenant_usage(db, tenant_id="t"))["search_bytes"]
    assert 0 < used <= 200
    # Replacing a doc frees its old size first.
    await index_doc(db, tenant_id="t", app_name="notes", doc_id="one", doc={"title": "b" * 40})
    with pytest.raises(KeepQuotaExceeded):
        await index_doc(db, tenant_id="t", app_name="notes", doc_id="two", doc={"title": "c" * 200})


async def test_nul_and_lone_surrogates_are_refused(db):
    """PostgreSQL cannot store either; refuse them as a bad request, not a server error."""
    for doc in ({"x": "a\x00b"}, {"a\x00": "b"}, {"x": ["ok", "\x00"]}, {"x": "\ud800"}):
        with pytest.raises(KeepBadRequest):
            await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="bad", doc=doc)
    await index_doc(db, tenant_id="tenant-a", app_name="notes", doc_id="fine", doc={"x": "back\\u0000slash"})
