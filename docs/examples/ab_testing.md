from ab_testing import Experiment, run, StratifiedSplitter, Optimizer

# Define a more complex experiment with stratified splitting
exp = Experiment("Stratified Experiment", ["Arm 1", "Arm 2", "Arm 3"],
              split_method=StratifiedSplitter())

# Define the optimization function
@optimizer
def optimize(results):
    return results['Arm 2']

# Run the experiment with 10 iterations
results = run(exp, optimizer=optimize, num_iterations=10)

print(results)
