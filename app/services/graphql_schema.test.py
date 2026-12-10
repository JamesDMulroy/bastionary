import pytest
from graphql_schema import Schema, Node, Field, Argument, Directive

def test_bare_schema():
    def resolve_field(field, value):
        return field.resolve(value)

    class Person(Node):
        def __init__(self, id):
            self.id = id

        @field_type
        def id(self):
            return self.id

    def resolve_id(self):
        return self.id

    def test_schema():
        person_schema = Schema(
            type_=Person,
            fields={
                'id': Field(
                    type_="ID",
                    resolve=resolve_field
                )
            }
        )

        person = person_schema.get_node(1)
        assert person.id == 1

    def test_missing_field():
        person_schema = Schema(
            type_=Person,
            fields={}
        )

        with pytest.raises(KeyError):
            person_schema.get_node(1).id

    def test_unexpected_field():
        person_schema = Schema(
            type_=Person,
            fields={
                'name': Field(type_="String")
            }
        )

        with pytest.raises(KeyError):
            person_schema.get_node(1).id
