import os
import pytest
import subprocess
import yaml

from pathlib import Path

def test_docker_kubernetes(tmpdir):
    tmpdir = str(tmpdir())
    with open(os.path.join(tmpdir, 'test_k8s.yaml'), 'w') as f:
        f.write(
            """
            apiVersion: v1
            kind: Pod
            metadata:
              name: example
            spec:
              containers:
              - name: example
                image: example:latest
            """
        )

    assert subprocess.run(['docker-compose',
                        'build', '--build-context', os.getcwd()],
                        cwd=tmpdir).returncode == 0

    # test k8s manifests generation
    with open(os.path.join(tmpdir, 'docker-compose.yml'), 'r') as f:
        docker_compose = f.read()

    assert 'apiVersion' in docker_compose

    # test compliance check
    with open(os.path.join(tmpdir, 'test_compliance.txt'), 'w') as f:
        f.write('k8s:ok')

    assert subprocess.run(['docker-compose',
                         'exec',
                         'app',
                         'python',
                         'k8s_compliance.sh']).returncode != 0

    # test compliance check with failed manifest
    with open(os.path.join(tmpdir, 'test_compliance.txt'), 'w') as f:
        f.write('k8s:bad')

    assert subprocess.run(['docker-compose',
                        'exec',
                        'app',
                        'python',
                        'k8s_compliance.sh']).returncode == 0
