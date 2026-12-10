class ProgressiveProfile:
    def __init__(self, steps):
        self.steps = steps
        self.completed_steps = set()

    def get_profile_steps(self):
        return self.steps

    def get_next_step(self):
        for step in self.steps:
            if step not in self.completed_steps:
                return step
        return None

    def complete_step(self, step):
        if step in self.steps:
            self.completed_steps.add(step)

    def calculate_profile_completeness(self):
        return len(self.completed_steps) / len(self.steps) if self.steps else 0
