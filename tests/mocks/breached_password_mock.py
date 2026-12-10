"""
from dataclasses import dataclasses

class BreachedPasswordData:
    def __init__(self, hash_type, hash_value, salt, iteration_count):
        self.hash_type = hash_value
        self.hash = hash_value
        self.salt = salt
        self.iteration_count = iteration_count

class BreachedPasswordFactory(dataclasses.FrozenInstance):
    def __init__(self, hash_type, hash_value, salt, iteration_count):
        self.breached_password = BreachedPasswordData(hash_type, hash_value, salt, iteration_count)

    def create_password(
        self, 
        password_type='bcrypt', 
        iteration_count=5, 
        salt='salt', 
        hash_value='hash', 
        hash_type='bcrypt', 
        password='password', 
        username='username'
    ):
        return self.breached_password(
            hash_type=hash_type, 
            hash_value=hash_value, 
            salt=salt, 
            iteration_count=iteration_count
        )

breached_password_factory = BreachedPasswordFactory()

def get_breached_password_data():
    return breached_password_factory.create_password()

def get_breached_password_with_default_hash_type():
    return breached_password_factory.create_password(hash_type='bcrypt')

def get_breached_password_with_default_salt():
    return breached_password_factory.create_password(salt='default_salt')

def get_breached_password_with_default_iteration_count():
    return breached_password_factory.create_password(iteration_count=10)

def get_breached_password_with_custom_hash_type_and_salt():
    return breached_password_factory.create_password(hash_type='argon2', salt='custom_salt')

def get_breached_password_with_custom_password_type():
    return breached_password_factory.create_password(password_type='argon2')

def get_breached_password_with_custom_username():
    return breached_password_factory.create_password(username='custom_user')

def get_breached_password_with_custom_password():
    return breached_password_factory.create_password(password='custom_password')

def get_breached_password_with_empty_password():
    return breached_password_factory.create_password(password='')

def get_breached_password_with_empty_username():
    return breached_password_factory.create_password(username='')
"""
