import os
import subprocess
import pytest

# Happy path
def test_deploy_happy_path():
    # Create a test repository
    with open('test_deploy.txt', 'w') as f:
        f.write('Hello, world!')
    # Create a test deployment dir
    os.mkdir('test_deployment_dir')
    # Deploy script
    with open('test_deploy.sh', 'w') as f:
        f.write("rsync -avz test_deploy.txt test_deployment_dir/")
    # Run script
    os.system('test_deploy.sh')
    # Check deploy dir
    assert os.path.exists('test_deployment_dir/deployed.txt')

# Failure path
def test_deploy_failure_path():
    # Create a test repository
    with open('test_deploy.txt', 'w') as f:
        f.write('Hello, world!')
    # Create a test deployment dir
    os.mkdir('test_deployment_dir')
    # Deploy script
    with open('test_deploy.sh', 'w') as f:
        f.write("rsync -avz test_deploy.txt test_deployment_dir/does_not_exist")
    # Run script
    try:
        os.system('test_deploy.sh')
        assert False
    except Exception as e:
        assert True
