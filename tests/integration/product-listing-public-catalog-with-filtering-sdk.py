# -*- coding: utf-8

import pytest

from sdk.types import PublicCatalog

def test_public_catalog_happy_path():
    catalog = PublicCatalog({"id": "catalog1", "products": ["product1", "product2"]})
    assert catalog.filter_by_id("catalog1") == ["product1", "product2"]

def test_public_catalog_none_product_ids():
    catalog = PublicCatalog({"id": None, "products": ["product1", "product2"]})
    assert catalog.filter_by_id(None) == []
