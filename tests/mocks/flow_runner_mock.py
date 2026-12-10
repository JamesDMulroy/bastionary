# Import standard library modules
import random
import string
import numpy as np
from collections import namedtuple
from dataclasses import dataclass

# Define dataclasses for test objects
@dataclass
class TestObject:
    name: str
    value: int

# Define factory function for creating realistic test objects
def create_test_object():
    names = list(string.ascii_letters)
    values = np.arange(100)
    return namedtuple("TestObject", ["name", "value"])(random.choice(names), random.choice(values))

# Define factory function for creating lists of realistic test objects
def create_test_objects(n):
    return [create_test_object() for _ in range(n)]

# Define factory function for creating realistic test arrays
def create_test_array(n):
    array = np.arange(n)
    return np.array(array)

# Define factory function for creating realistic test tuples
def create_test_tuple(n):
    return tuple(create_test_objects(n))

# Define factory function for creating realistic test dataframes
def create_test_dataframe(n):
    import pandas as pd
    data = {i: create_test_object() for i in range(n)}
    return pd.DataFrame(data)

# Define factory function for creating realistic test series
def create_test_series(n):
    import pandas as pd
    data = [create_test_object() for _ in range(n)]
    return pd.Series(data)

# Export factory functions
test_object = create_test_object()
test_objects = create_test_objects(10)
test_array = create_test_array(100)
test_tuple = create_test_tuple(10)
test_dataframe = create_test_dataframe(10)
test_series = create_test_series(10)
