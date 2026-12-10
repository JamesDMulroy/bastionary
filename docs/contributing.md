# Contributing Guide for Bastionary
## Setup

1. Clone the repository: `git clone https://github.com/your-repo-url.git`
2. Create a new Python 3.9+ environment: `python3 -m venv bastionary`
3. Activate the environment: `source venv/bin/activate` (for Linux/Mac) or `venv/Scripts/activate` (for Windows)
4. Install required packages: `pip install -r requirements.txt`
5. Install required packages for dependencies: `pip install -r bastionary/requirements.txt`

## Style

1. Follow PEP 8 for Python style guide.
2. Use consistent naming conventions for variables, functions, and classes.
3. Use meaningful variable names.
4. Follow the 80 character limit for lines.
5. Use type hinting for function parameters and return types.

## Testing

1. Run `python -m tests`
2. Check for coverage: `coverage run -m tests`
3. Run tests with different inputs and edge cases.

## PR Checklist

1. Make sure all tests pass.
2. Add necessary documentation for new features/bug fixes.
3. Add yourself to the changelog.
4. Check for style guides.
5. Make sure your PR doesn't break anything.
6. Add unit tests for new features.
7. Check the documentation for any typos.
