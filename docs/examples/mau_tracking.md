from mau_tracking import TrackPoint, Tracker

# create a tracker with a custom distance metric
tracker = Tracker(distance_metric='euclidean')

# track a set of points with different distances
points = [
    TrackPoint(x=1, y=3, t=5),
    TrackPoint(x=2, y=4, t=6),
    TrackPoint(x=3, y=5, t=7),
]

# add the points to the tracker
for point in points:
    tracker.add_point(point)

# get the distances between all pairs of points
distances = tracker.get_distances()

# print the distances
for i in range(len(distances)):
    for j in range(i+1, len(distances)):
        print(f'distance between point {i+1} and point {j+1}: {distances[i, j]}')
