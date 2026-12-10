import numpy as np
from domain_auto_join import domain_auto_join

# Define two arrays with different data types
arr1 = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float32)
arr2 = np.array([[7, 8, 9], [10, 11, 12]], dtype=np.int64)

# Join arrays using domain_auto_join function with custom join function
def custom_join(x):
    return x + 1

joined_arr = domain_auto_join(arr1, arr2, join_func=custom_join)

print(joined_arr)
