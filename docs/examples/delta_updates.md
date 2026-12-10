import numpy as np
from delta_updates import DeltaUpdates

# create a simple updates data structure
data = np.array([1, 2, 3, 4, 5])

# create an instance of DeltaUpdates with 2 slots
du = DeltaUpdates(2)

# update 1 and 2 with delta updates
du.update(1, data[0])
du.update(2, data[1])

# print the updated data structure
print(du.data)
