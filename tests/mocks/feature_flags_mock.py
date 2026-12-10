from __future__ import division

import numpy as np

def create_bastionary_data():
    np.random.seed(42)

    def create_random_feature_data():
        return np.random.randn(4, 10, 10)

    def create_fixed_feature_data():
        return np.array(
            [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]], dtype=np.float32
        )

    def create_bastionary_config():
        config = np.random.randint(0, 2, size=(4, 4))
        return config

    def create_bastionary_data():
        return create_bastionary_config(), create_fixed_feature_data(), create_random_feature_data()

    def test_bastionary_data():
        config, feature1, feature2 = create_bastionary_data()
        return config, feature1, feature2

    return test_bastionary_data
