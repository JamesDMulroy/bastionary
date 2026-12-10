#!/usr/bin/env python
# 1: Cross-organization collaboration: test cross_org.py router happy-path

from cross_org import router

def test_cross_org_router_happy_path():
    user_a = router.create_user('Alice', 'Alice@localhost')
    user_b = router.create_user('Bob', 'Bob@localhost')
    project = router.create_project('My Project')
    project_id = project.id
    user_a_invite = router.invite_to_project(project_id, user_b.id)
    assert router.accept_invitation(user_b.id, user_a.id, project_id)
    assert router.shared_projects(user_a.id, project_id)
    assert router.shared_projects(user_b.id, project_id)
    assert router.leave_project(user_a.id, project_id)
    assert router.leave_project(user_b.id, project_id)
    assert router.destroy_project(project_id)

def test_cross_org_router_failure_path():
    user_a = router.create_user('Alice', 'Alice@localhost')
    user_b = router.create_user('Bob', 'Bob@localhost')
    project = router.create_project('My Project')
    project_id = project.id
    user_a_invite = router.invite_to_project(project_id, user_b.id)
    assert router.reject_invitation(user_b.id, user_a.id, project_id)
    try:
        router.accept_invitation(user_b.id, user_a.id, project_id)
    except router.InvitationError:
        pass
    assert router.join_project(user_b.id, project_id)
    assert router.leave_project(user_b.id, project_id)
    assert router.destroy_project(project_id)
