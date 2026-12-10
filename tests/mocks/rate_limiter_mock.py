"""
# Bastionary factory for rate_limiter module

class RateLimiterMock:
    def __init__(self, max_tokens, time_window):
        self.max_tokens = max_tokens
        self.time_window = time_window
        self.tokens = 0
        self.last_reset = 0

    def acquire(self):
        current_time = time.time()
        if self.last_reset < current_time:
            tokens_to_add = self.max_tokens / self.time_window
            self.tokens = min(self.max_tokens, self.tokens + tokens_to_add)
            self.last_reset = current_time
        if self.tokens > 0:
            self.tokens -= 1
            return True
        return False

def factory(max_tokens=100, time_window=60):
    return RateLimiterMock(max_tokens, time_window)
"""
