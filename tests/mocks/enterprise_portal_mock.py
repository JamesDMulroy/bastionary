from dataclasses import dataclass

@dataclass
class Person:
    first_name: str
    last_name: str
    age: int
    email: str

@dataclass
class Address:
    street: str
    city: str
    zip: str

@dataclass
class User:
    person: Person
    address: Address

@dataclass
class Enterprise:
    name: str
    users: list[User]

@dataclass
class UserFactory:
    def create_user(self, first_name: str, last_name: str, age: int, email: str, street: str, city: str, zip: str) -> User:
        user = User(person=Person(first_name=first_name, last_name=last_name, age=age, email=email), address=Address(street=street, city=city, zip=zip))
        return user

@dataclass
class Factory:
    def create_enterprise(self, name: str, users: list[User]) -> Enterprise:
        enterprise = Enterprise(name=name, users=users)
        return enterprise

def get_user_fixture(name: str, last_name: str, age: int, email: str, street: str, city: str, zip: str) -> User:
    user_fixture = UserFactory().create_user(name, last_name, age, email, street, city, zip)
    return user_fixture

def get_enterprise_fixture(name: str, users: list[User]) -> Enterprise:
    user_list = [get_user_fixture("John", "Doe", 30, "john.doe@example.com", "123 Main St", "Anytown", "12345") for i in range(10)]
    fixture = Factory().create_enterprise(name, user_list)
    return fixture
