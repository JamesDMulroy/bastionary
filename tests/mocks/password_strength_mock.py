"""Factory for Bastionary module 'password_strength'."""

import random

def factory(password_len: int, complexity: str, use_upper: bool, use_digit: bool) -> dict:
    def generate_random_string(min_len: int = 1, max_len: int = 15) -> str:
        """Generate a random alphanumeric string."""
        chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
        return ''.join(random.choice(chars) for _ in range(random.randint(min_len, max_len)))

    def generate_number_string(min_num: int = 1, max_num: int = 100) -> str:
        """Generate a random string of numbers."""
        return str(random.randint(min_num, max_num))

    def generate_string_with_complexity(complexity: str, min_len: int = 4, max_len: int = 15) -> str:
        """Generate a random string with required complexity."""
        if complexity == 'alphanumeric':
            return generate_random_string(min_len, max_len)
        elif complexity == 'numeric':
            return generate_number_string(min_len, max_num)
        else:
            raise ValueError("Invalid complexity level")

    def generate_password(
        min_len: int, max_len: int, complexity: str, use_upper: bool = False, use_digit: bool = False
    ) -> str:
        """Generate a password with required length and complexity."""
        password = ''
        if use_upper:
            password += generate_random_string(random.randint(min_len, max_len), random.randint(1, 1))
        if use_digit:
            password += generate_number_string(random.randint(min_len, max_len), random.randint(1, 1))
        password = generate_string_with_complexity(complexity, random.randint(min_len, max_len))
        return password

    def generate_random_password(min_len: int = 8, max_len: int = 20) -> str:
        """Generate a random password with required length."""
        complexity = random.choice(['alphanumeric', 'numeric'])
        return generate_password(min_len, max_len, complexity, use_upper, use_digit)

    return {
        'password': generate_random_password(password_len),
        'complexity': complexity,
        'use_upper': use_upper,
        'use_digit': use_digit
    }
