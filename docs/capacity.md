**Bastionary Capacity Model**
.petunatime.py
import numpy as np
from sklearn.linear_model import LinearRegression

# Workload model
class WorkloadModel:
    def __init__(self, baseline_load):
        self.base_load = baseline_load
        self.load_factors = np.array([0.9, 1.1, 1.1, 0.9, 0.7])  # assume 5 factors

    def get_capacity(self, factor):
        return self.base_load * self.load_factors[factor]

# Resource sizing
class ResourceSizing:
    def __init__(self, num_resources):
        self.num_resources = num_resources

    def get_size(self, workload_factor):
        return 1000 * self.num_resources

# Scaling triggers
class ScalingTriggers:
    def __init__(self, scaling_thresholds):
        self.scaling_thresholds = scaling_thresholds

    def should_scale(self, workload_factor):
        return workload_factor > self.scaling_thresholds[0]

# Cost model
class CostModel:
    def __init__(self, base_cost, scaling_cost):
        self.base_cost = base_cost
        self.scaling_cost = scaling_cost

    def get_cost(self, size):
        return self.base_cost + self.scaling_cost * size

# Capacity calculation
def calculate_capacity(workload_factor, num_resources):
    workload = WorkloadModel(100)
    resource_size = ResourceSizing(num_resources)
    scaling_triggers = ScalingTriggers([0.9, 1.1, 1.1, 0.9, 0.7])
    cost_model = CostModel(1000, 500)

    capacity = workload.get_capacity(workload_factor)
    resource_size = resource_size.get_size(workload_factor)
    scaling_trigger = scaling_triggers.should_scale(workload_factor)
    cost = cost_model.get_cost(resource_size)

    return capacity, cost, scaling_trigger
