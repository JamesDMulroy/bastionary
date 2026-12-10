#!/usr/bin/env python
import pytest

from scripts.generate_blogs import generate_blogs

class TestGenerateBlogs:
    def test_generate_blogs_happy_path(self):
        # Arrange
        input_data = {
            'username': 'john.doe@example.com',
            'password': '123456'
        }
        expected_output = {
            'blog': ['Blog 1', 'Blog 2', 'Blog 3']
        }
        # Act
        output = generate_blogs(input_data)
        # Assert
        assert output == expected_output

    def test_generate_blogs_empty_input(self):
        # Arrange
        input_data = {}
        # Act
        output = generate_blogs(input_data)
        # Assert
        assert output == {}
