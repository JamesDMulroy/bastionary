"""
import numpy as np

def create_random_array():
    return np.random.rand(100)

def create_random_dataframe():
    return np.random.rand(100, 100)

def create_empty_dataframe():
    return np.empty(0, dtype='float64')

def create_dataframe_with_index():
    import pandas as pd
    return pd.DataFrame(np.random.rand(100, 100), columns=['A', 'B', 'C'])

def create_dataframe_with_index_and_columns():
    import pandas as pd
    import numpy as np
    data = np.random.rand(100, 100)
    index = np.arange(100)
    return pd.DataFrame(data, index=index, columns=['A', 'B', 'C'])

def create_empty_list():
    return list()
"""
