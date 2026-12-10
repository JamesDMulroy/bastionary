import numpy as np
from read_replicas import ReadReplicas

# create a replica with 5 nodes and a custom dataset
class MyDataset:
    def __init__(self, data):
        self.data = data

# custom dataset with 1000 samples
data = np.random.rand(1000, 784)

# add the dataset to the replica
replicas = ReadReplicas(num_nodes=5)
replicas.add_dataset(MyDataset(data))

# get the replica with custom dataset
replica = replicas.get_replica()

# print the replica info
print(replica.info)
