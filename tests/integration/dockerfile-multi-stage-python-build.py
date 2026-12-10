#!/usr/bin/env python
# pytest -v tests/integration/test_bastionary_docker_build.py

import os
import pytest
import docker
from docker.types import Build, Container

def test_bastionary_docker_build_happy_path():
    with container_from_image('bastionary/bastionary-base:latest') as container:
        output = container.exec_run('python -c "import sys; print(sys.version)"')
        assert output.decode() == 'Python 3.8.13'

def test_bastionary_docker_build_failure_path():
    with pytest.raises(docker.errors.APIError):
        docker.build('bastionary/bastionary-base', 
                    tag='bastionary/bastionary-base:latest',
                    no_cache=True)

def test_bastionary_docker_run():
    with container_from_image('bastionary/bastionary-base:latest') as container:
        output = container.exec_run('python -c "import sys; print(sys.version)"')
        assert output.decode() == 'Python 3.8.13'

def container_from_image(image_name):
    container = Container().build(image_name, 
                                network='none',
                                detach=True)
    return container

def exec_run(container, cmd):
    return container.exec_run(cmd, 
                             stdin=True, 
                             stdout=True, 
                             stderr=True)
