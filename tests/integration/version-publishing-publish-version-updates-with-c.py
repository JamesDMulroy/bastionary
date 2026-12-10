import pytest
import subprocess

def test_update_publish_success():
    # Given: create a new repo in test fixtures directory
    subprocess.run(['git', 'add', 'versioning.json'])
    subprocess.run(['git', 'commit', '-m', 'Test update-patch commit'])

    # Given: run the publish command
    subprocess.run(['python', 'scripts/update-patch.py', 'UPDATE.PUBLISH'])

    # Then: check the versioning.json file has been updated
    with open('versioning.json', 'r') as f:
        version = f.read()
        assert version == '{"version": "1.0.0"}'

def test_update_publish_failure(tmp_path):
    # Given: create a new temp directory
    import os
    temp_dir = tmp_path / 'temp-repo'

    # Given: create a new git repo in temp directory
    os.mkdir(temp_dir)
    subprocess.run(['git', 'add', 'versioning.json'])
    subprocess.run(['git', 'commit', '-m', 'Test update-patch commit'])

    # Given: run the publish command with invalid arguments
    result = subprocess.run(['python', 'scripts/update-patch.py', 'INVALID.OPERATION'], cwd=temp_dir)

    # Then: assert the publish command returns a non-zero exit status
    assert result.returncode != 0
