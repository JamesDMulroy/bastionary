from abc import ABC, ABCMeta

class Person(ABCMeta):
    def __init__(self, name):
        self.name = name

    def greet(self):
        return f"Hello, I'm {self.name}!"

class Impostor:
    def __init__(self, name, fake_age):
        self.name = name
        self.fake_age = fake_age

    def greet(self):
        return f"Hello, I'm {self.name}, age {self.fake_age}!"

def factory(person_class, name, fake_age=None):
    if person_class == 'Person':
        return Person(name, fake_age)
    elif person_class == 'Ipostor':
        return Impostor(name, fake_age)
    else:
        return None

def create_person(name):
    return factory('Person', name)

def create_impostor(name, fake_age=42):
    return factory('Ipostor', name, fake_age)

def create_real_person(name):
    return create_person(name)

def create_real_impostor(name):
    return create_impostor(name, 25)
