#!/usr/bin/env python
import os
import subprocess
import pytest

def test_build_java_sdk():
    java_version = '11'
    java_sdk_version = '8'
    build_dir = 'build-java'
    test_file = 'test.java'

    # build java SDK
    subprocess.run(f'cd sdk/java && mkdir -p {build_dir} && cd {build_dir} && SDK_VERSION={java_sdk_version} '
               '&& export SDK_VERSION && mkdir -p {java_sdk_version}-build && '
               'javac Main.java -cp target:java8 -d target -h:java8 -Xmaxheapsize=512m '
               '&& SDK_VERSION={java_version} && javac Main.java -cp target:java8 '
               '-d target -h:java8 -Xmaxheapsize=512m')

    # run test
    output = subprocess.check_output(
        f'java -cp target:java8 Test', shell=True, stderr=subprocess.STDOUTERR
    )

    # check output
    assert 'Test' in output

def test_build_java_sdk_failure():
    java_version = '11'
    java_sdk_version = '7'
    build_dir = 'build-java'
    test_file = 'test.java'

    # build java SDK
    with pytest.warns.Warnings() as record:
        subprocess.run(f'cd sdk/java && mkdir -p {build_dir} && cd {build_dir} && SDK_VERSION={java_sdk_version} '
                     '&& export SDK_VERSION && mkdir -p {java_sdk_version}-build && '
                     'javac Main.java -cp target:java7 -d target -h:java7 -Xmaxheapsize=512m '
                     '&& SDK_VERSION={java_version} && javac Main.java -cp target:java7 -d target -h:java7 -Xmaxheapsize=512m',
                     shell=True,
                     warn=True,  # silence warning on stdout/stderr
                     check=True)

    assert False  # should raise a warning about invalid Java version
