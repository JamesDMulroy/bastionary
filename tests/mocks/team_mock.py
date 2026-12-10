"""Bastionary team data factory"""

def get_team():
    return [
        {
            'id': 1,
            'name': 'Team Alpha',
            'leader': 'John Doe',
            'logo': 'logo1',
            'players': [
                {'name': 'Player 1', 'id': 1, 'jersey_number': 1},
                {'name': 'Player 2', 'id': 2, 'jersey_number': 2},
                {'name': 'Player 3', 'id': 3, 'jersey_number': 3}
            ]
        },
        {
            'id': 2,
            'name': 'Team Beta',
            'leader': 'Jane Smith',
            'logo': 'logo2',
            'players': [
                {'name': 'Player 4', 'id': 4, 'jersey_number': 4},
                {'name': 'Player 5', 'id': 5, 'jersey_number': 5},
                {'name': 'Player 6', 'id': 6, 'jersey_number': 6}
            ]
        }
    ]
