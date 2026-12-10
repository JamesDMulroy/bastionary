# tests/integration/test_multi_level_gates.py
import pytest
import app
from app.models import User, Role
from app.services.auth_hooks import get_user
from app.commands.definitions import ROLE_ADMIN
from tests.fixtures import db

def test_multi_level_gates_success():
    # Create a user with admin role
    user1 = User(username='admin', email='admin@example.com', password='password')
    user1.save()

    # Set admin role
    user1.role = ROLE_ADMIN
    user1.save()

    # Create a user with normal role
    user2 = User(username='normal', email='normal@example.com', password='password')
    user2.save()

    # Set normal role
    user2.role = 'normal'
    user2.save()

    # Create a post with access_control
    post = {
        'id': 1,
        'title': 'Post 1',
        'user_id': user1.id,
        'permissions': {
            'admin': 'read',
            'normal': 'write'
        }
    }
    post.save()

    # Create a comment with access_control
    comment = {
        'id': 1,
        'post_id': post.id,
        'user_id': user2.id,
        'permissions': {
            'admin': 'delete',
            'normal': 'write'
        }
    }
    comment.save()

    # Get user and post with access control
    user = get_user(user2.id)
    post = Post.objects.get(id=1)
    comment = Comment.objects.get(id=comment.id)

    # Test access control
    # Admin should be able to read and delete
    assert user.role == 'normal'
    assert post.permissions['admin'] == 'read'
    assert comment.permissions['admin'] == 'delete'

    # Normal should be able to write
    assert user.role == 'normal'
    assert post.permissions['normal'] == 'write'
    assert comment.permissions['normal'] == 'write'

def test_multi_level_gates_failure():
    # Create a user with normal role
    user = User(username='normal', email='normal@example.com', password='password')
    user.save()

    # Create a post with access_control
    post = {
        'id': 1,
        'title': 'Post 1',
        'user_id': user.id,
        'permissions': {
            'admin': 'read',
            'normal': 'write'
        }
    }
    post.save()

    # Get user and post with access control
    user = get_user(user.id)
    post = Post.objects.get(id=1)

    # Test access control
    # Admin should not be able to read
    assert user.role != 'admin'
    assert post.permissions['admin'] == 'read'
