import pytest

# test per-product scoping
def test_product_flag_flagged():
    from product_features import product_feature_flag, product_feature_flags_dict

    # happy path
    product_id = "my_product"
    assert product_feature_flag(product_id) == True

def test_product_flag_not_found():
    from product_features import product_feature_flag, product_feature_flags_dict

    # failure path
    product_id = "non_existent_product"
    assert product_feature_flag(product_id) == False
