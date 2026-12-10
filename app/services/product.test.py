from bastion import product

def test_product_happy_path():
    result = product([1, 2, 3])
    assert result == 6

def test_product_empty():
    result = product([])
    assert result == 1

def test_product_one_element():
    result = product([1])
    assert result == 1
