from flow_engine import FlowEngine, Stage

# Define a pipeline with two stages
pipeline = [
    Stage('stage1', {'input': 'input_data', 'operation': 'split'}),
    Stage('stage2', {'input': 'stage1.output', 'operation': 'transform'})
]

# Create a flow with the pipeline
flow = FlowEngine()
flow.add_pipeline('example_flow', pipeline)
print(flow.generate_flow('example_flow', {'input': 'input_data', 'output': 'output_data'}))
