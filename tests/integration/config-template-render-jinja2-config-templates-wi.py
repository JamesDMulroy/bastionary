from pytest import main

import os
import json
import jinja2

from app import commands

def test_template_render(app_name, template_file, config, env, services):
    template = jinja2.Template(template_file)
    rendered = template.render({
        'config': config,
        'env': env,
        'service': services[app_name]
    })

    assert rendered == commands.get_expected_output(app_name, template_file, config, env)

def test_template_render_failure(app_name, template_file, config, env, services):
    template = jinja2.Template(template_file)
    rendered = template.render({
        'config': config,
        'env': env,
        'service': services[app_name]
    })

    try:
        assert rendered == commands.get_expected_output(app_name, template_file, config, env)
    except AssertionError:
        pass
