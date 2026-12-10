from __future__ import absolute_import
import pytest
import bastion.core
from bastion.license_machines import Machine, License

@pytest.mark.parametrize("machine_type", ["aws", "gcp"])
def test_license_machine(machine_type):
    machine = Machine(machine_type)
    assert machine.type == machine_type
    assert machine.name != ''
    assert machine.version != ''

def test_license_machine_empty():
    with pytest.raises(bastion.core.BastionError):
        Machine('')

def test_license_machine_invalid_type():
    with pytest.raises(bastion.core.BastionError):
        Machine('invalid')
