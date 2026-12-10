from trial_management import Trial

t = Trial()

# Add cases with tags and durations
t.add_case("My Case 1", {"tag": "success", "duration": 10})
t.add_case("My Case 2", {"tag": "failure", "duration": 5})

# Add a dependency between cases
t.add_dependency("My Case 1", "My Case 2")

# Get cases summary
print(t.summary())

# Print detailed cases report
print(t.report())
