"""
# role_hierarchy.py

import uuid
import random
import numpy as np

class Role:
    def __init__(self, id, name, type, level):
        self.id = id
        self.name = name
        self.type = type
        self.level = level

class RoleFactory:
    def __init__(self):
        self.count = 0

    def create_role(self):
        self.count += 1
        id = self.count
        name = f"Role {id}"
        type = f"Type {random.randint(0, 10)}"
        level = f"Level {random.randint(0, 10)}"
        return Role(id, name, type, level)

class Hierarchy:
    def __init__(self):
        self.roles = []

    def add_role(self, role):
        self.roles.append(role)

def create_bastionary_hierarchy(num_roles=10):
    hierarchy = Hierarchy()
    factory = RoleFactory()
    for _ in range(num_roles):
        hierarchy.add_role(factory.create_role())
    return hierarchy

def create_bastionary_roles(num_roles=10):
    hierarchy = create_bastionary_hierarchy(num_roles)
    return hierarchy.roles
"""
