from flow_runner import FlowRunner
from flow_runner import flow

def example_flow_definition(flow_name, flow_data):
    return FlowRunner(flow_name, flow_data).run()

# Example usage:
flow_definition = {'name': 'Complex Flow', 
                  'nodes': [{'name': 'Node 1', 'type': 'Start', 'inputs': [0], 
                            'outputs': [1]}, 
                            {'name': 'Node 2', 'type': 'Merge', 'inputs': [0, 1], 
                            'outputs': [0]}], 
                  'edges': [(0, 1), (1, 0)]}

result = example_flow_definition('Complex Flow', flow_definition)
print(result)
