# -*- coding: utf-8 -*-

import pytest

from app import db, models, schema

def test_app_crud():
    # Create
    app = models.App(name='Test App')
    db.session.add(app)
    db.session.commit()
    assert app.id == 1

    # Read
    app = db.session.query(models.App).first()
    assert app.name == 'Test App'

    # Update
    app.name = 'Updated App'
    db.session.commit()

    # Delete
    db.session.delete(app)
    db.session.commit()

def test_app_crud_failure():
    # Create with empty name
    with pytest.raises(db.ModelError):
        app = models.App(name='')
        db.session.add(app)
        db.session.commit()
