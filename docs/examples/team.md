from team import Team, Member

# Create a team with 3 members and 2 roles
team = Team("Development Team")
team.add_member("John Doe", "Software Engineer")
team.add_member("Jane Doe", "Data Scientist")
team.add_member("Bob Smith", "DevOps Engineer")
team.add_member("Alice Brown", "Data Engineer")

# Create a team member with custom fields
custom_member = Member("Charlie Davis", "DevOps Engineer", {"favorite_language": "Python", "favorite_food": "Pizza"})

# Add custom member to team
team.add_member(custom_member)
print(team.members)  # Output: {'John Doe': 'Software Engineer', 'Jane Doe': 'Data Scientist', 'Bob Smith': 'DevOps Engineer', 'Alice Brown': 'Data Engineer', 'Charlie Davis': 'DevOps Engineer', {'favorite_language': 'Python', 'favorite_food': 'Pizza'}}
