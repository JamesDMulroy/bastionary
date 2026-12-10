# Import the library and create a more complex activity with relationships
import activity
from org_activity import *

# Create two entities
activity1 = activity.create_entity(
    name="Entity 1",
    description="This is entity 1",
    attributes={"color": "red", "shape": "square"}
)

activity2 = activity.create_entity(
    name="Entity 2",
    description="This is entity 2",
    attributes={"color": "blue", "shape": "circle"}
)

# Create a basic activity with a description and two entities
basic_activity = activity.create_activity(
    name="Test Activity",
    description="This is a test activity",
    entities=[activity1, activity2]
)

# Create relationships between entities
activity1.add_relationship(basic_activity, activity.ATTRIBUTE_HAS_PARTICIPANT)
activity2.add_relationship(basic_activity, activity.ATTRIBUTE_HAS_PARTICIPANT)

# Print the activity details
print(basic_activity.to_json())
