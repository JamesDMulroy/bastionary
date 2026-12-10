from unittest import main, TestCase

def assert_stop_stack(stack_name):
    result = run_bastion_command(f"SERVICE.STOP_STACK {stack_name}")
    if result["status"] == "success":
        return True
    else:
        return False

def run_bastion_command(command):
    try:
        output = subprocess.check_output(command, shell=True)
        return {"status": "success", "output": output}
    except subprocess.CalledProcessError as e:
        return {"status": "error", "output": str(e)}

class TestServiceStopStack(TestCase):
    def test_stop_stack(self):
        result = assert_stop_stack("MyStack")
        assert result["status"] == "success"

    def test_stop_stack_failure(self):
        result = assert_stop_stack("NonExistentStack")
        assert result["status"] == "error"
