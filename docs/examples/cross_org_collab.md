from cross_org_collab import Collaborator

# Create two collaborators
alice = Collaborator("Alice", "alice@example.com")
bob = Collaborator("Bob", "bob@example.com")

# Create a project with title and description
project = alice.create_project("My Project", "This is a project description")

# Add tasks and comments to the project
project.add_task("Task 1", "This is a task description")
project.add_comment("This is a comment")

# Get project details
print(project.id)  # Output: 1
print(project.title)  # Output: My Project
print(project.description)  # Output: This is a project description
