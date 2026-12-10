"""
import random

def generate_data():
    names = ["John", "Doe", "Jane", "Doe", "Alice", "Bob", "Smith"]
    countries = ["USA", "UK", "Canada", "Australia", "Germany", "France"]
    return {
        "name": random.choice(names),
        "country": random.choice(countries)
    }

def generate_audit_data():
    data = generate_data()
    return {
        "id": random.randint(1, 1000),
        "username": data["name"],
        "country": data["country"],
        "timestamp": random.randint(1, 1000000)
    }

def generate_audit_data_list():
    return [generate_audit_data() for _ in range(10)]

def generate_audit_data_dict():
    return {
        "data": generate_audit_data_list()
    }
"""
