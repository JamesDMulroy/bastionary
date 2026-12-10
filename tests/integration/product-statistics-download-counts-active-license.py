from app import definitions

def test_product_stats():
    # Arrange
    product = definitions.Product(name='product1')
    product.downloads = 100
    product.active_licenses = 20
    product.revenue = 1000

    # Act
    stats = definitions.ProductStatistics(product)

    # Assert
    assert stats.downloads == 100
    assert stats.active_licenses == 20
    assert stats.revenue == 1000

def test_product_stats_failure():
    # Arrange
    product = definitions.Product(name='product2')
    product.downloads = None
    product.active_licenses = None
    product.revenue = None

    # Act
    stats = definitions.ProductStatistics(product)

    # Assert
    assert stats.downloads == 0
    assert stats.active_licenses == 0
    assert stats.revenue == 0
