from bastionary import Updates
import pandas as pd

# Create a DataFrame and add some data
df = pd.DataFrame({'name': ['John', 'Jane', 'Joe'], 'age': [25, 30, 35]})

# Create an Updates object
updates = Updates()

# Add the DataFrame data to the Updates object
updates.add(df, 'data')

# Add some extra updates
updates.add('name', 'John Doe')
updates.add('age', 40)

# Print the updated data
print(updates.get_all())
