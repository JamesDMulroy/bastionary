"""
# Factory for generating realistic session limits data
"""

import numpy as np

def create_session_limits_factory():
    def create_session_limits(n_users=100, n_queries=5):
        """Create a session limits fixture with n_users users and n_queries queries"""
        np.random.seed(42)
        user_ids = np.random.randint(1, 1000, n_users)
        timestamps = np.random.randint(1, 1000, n_users)
        session_limits = {
            'user_id': [i for i in user_ids],
            'session_start_time': [int(t) for t in timestamps],
            'query_num': np.random.randint(1, n_queries, n_users)
        }
        return session_limits

    return create_session_limits
