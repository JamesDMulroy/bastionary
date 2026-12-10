import pytest

from app.models.product import Product

@pytest.mark.parametrize("product,expected_product", [
    ("https://example.com/product/abc", "Product: ABC - Title"),
    ("https://example.com/product/abc", "Product: ABC - Title - Description"),
])
def test_get_product_title_from_url(product, expected_product):
    p = Product(product)
    assert p.title == expected_product

def test_invalid_url():
    with pytest.raises(ProductError):
        p = Product("https://example.com/abc/def")
        p.get_title()
