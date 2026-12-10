#!/usr/bin/env python

import random
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Tuple

@dataclass
class EmailTemplateFactory:
    def __init__(self):
        self.templates = {
            'template1': [
                ('Subject: Test', 'This is a test email.', 'Hello, {name}'),
                ('Subject: Another test', 'This is another test.', 'Hi, {name}'),
            ],
            'template2': [
                ('Subject: Another test', 'This is yet another test.', 'Hi, {name}'),
                ('Subject: Yet another test', 'This is a test for {name}.'),
            ]
        }

    def create_template(self, template_id: str, name: str) -> str:
        if template_id not in self.templates:
            raise ValueError('Template not found')
        return '\n'.join([
            f'{subject.format(name=name)}\n{body.format(name=name)}'
            for subject, body, subject_params in self.templates[template_id]
        ])


@dataclass
class User:
    id: int
    name: str
    email: str

    def __init__(self, id: int, name: str, email: str):
        self.id = id
        self.name = name
        self.email = email


def create_user(id: int, name: str, email: str) -> User:
    return User(id, name, email)


def random_user() -> User:
    return create_user(
        random.randint(1, 100),
        ''.join(random.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(10)),
        ''.join(random.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(10)) + '@' + ''.join(
                random.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(5)) + '.com'
    )


EMAIL_TEMPLATES = EmailTemplateFactory()
EMAIL_USERS = [create_user(1, 'John', 'john@example.com'), create_user(2, 'Jane', 'jane@example.com')]

def create_email(template_id: str, user: User) -> str:
    return EMAIL_TEMPLATES.create_template(template_id, user.name)
