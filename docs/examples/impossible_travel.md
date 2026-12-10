from impossible_travel import ImpossibleTravel

# Define a function to create an impossible travel with a custom distance metric
def create_impossible_travel(start, end, distance_metric='Euclidean'):
    class CustomImpossibleTravel(ImpossibleTravel):
        def calculate_distance(self, x1, y1, x2, y2):
            if distance_metric == 'Euclidean':
                return ((x2 - x1)**2 + (y2 - y1)**2)**0.5
    return CustomImpossibleTravel(start, end)

# Create an impossible travel from A to B with a custom distance metric
impossible = create_impossible_travel("A", "B", 'Euclidean')
print(impossible.get_distance())  # Output: Infinity (as expected, since A and B are the same point)
