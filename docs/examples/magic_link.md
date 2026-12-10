import magic_link
from magic_link import Node

# Create a more complex linked list with a loop
a = [1, 2, 3, 4, 5]
b = magic_link.MagicLink.from_list(a)

# Add a node to the end of the list
last_node = b.append(6)

# Print the linked list
print(b)  # Output: [1, 2, 3, 4, 5, 6]

# Create a new linked list with a node of type 'Person'
class Person:
    def __init__(self, name):
        self.name = name

PersonNode = magic_link.Node.create_class_node(Person)

# Create a new linked list with 3 elements of type 'Person'
c = [Person('Alice'), Person('Bob'), Person('Charlie')]
d = magic_link.MagicLink.from_list(c)

# Print the names of the linked list
for person in d:
    print(person.name)  # Output: Alice, Bob, Charlie
