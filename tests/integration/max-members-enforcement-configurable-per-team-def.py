import pytest
from alembic import create_alembic_migrations, assert_migration_matches

# Happy path test
def test_max_members_enforcement_5():
    # Given: Create an empty db with max_members set to 5
    migrations = create_alembic_migrations()
    migrations.migrate_up()
    migrations.migrate_down()

    # When: Add a team with more than 5 members
    from app.models import Team
    team = Team(members=10)
    team.save()

    # Then: The team's max_members field is updated to 5
    team = Team.objects.get(id=team.id)
    assert team.max_members == 5

# Failure path test
def test_max_members_enforcement_0():
    # Given: Create an empty db with max_members set to 0
    migrations = create_alembic_migrations()
    migrations.migrate_up()
    migrations.migrate_down()

    # When: Add a team with 1 member
    from app.models import Team
    team = Team(members=1)
    team.save()

    # Then: The team's max_members field is not updated
    team = Team.objects.get(id=team.id)
    assert team.max_members == 0

    # Assert an error is raised
    with pytest.raises(ValidationError):
        team.save()
