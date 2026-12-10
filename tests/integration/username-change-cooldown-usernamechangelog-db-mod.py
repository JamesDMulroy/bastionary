from __future__ import division, print_function, unicode_literals, with_statement
from unittest import main, skip, expected

def test_username_change_log():
  def setup_db():
    import username_change_log
    from datetime import datetime
    from sqlalchemy import Column, Integer, String, create_engine, types
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import session
    engine = create_engine('sqlite://')
    Session = session.ormsessionmaker()
    session_ = Session(bind=None)
    Base = declarative_base()
    class UsernameChangeLog(Base):
      class Meta:
        table_name = 'username_changes'
      id = Column(Integer, primary_key=True)
      username = Column(String)
      timestamp = Column(DateTime)
    return username_change_log, engine, session_

  def teardown_db():
    import os
    os.remove('test_username_change_log.db')

  def test_username_change_cooldown():
    import username_change_log
    from datetime import timedelta
    username, engine, session_ = setup_db()
    session_.add(username(username='Alice', timestamp=None))
    session_.add(username(username='Bob', timestamp=None))
    session_.add(username(username='Charlie', timestamp=None))
    session_.commit()
    session_.close()
    session_ = session_(bind=engine, expire=True)
    cooldown_time = timedelta(minutes=5)
    assert username_change_log.is_cooldown('Alice') == False
    assert username_change_log.is_cooldown('Bob') == False
    assert username_change_log.is_cooldown('Charlie') == True
    session_.delete(username(username='Charlie'))
    session_.commit()
    session_.close()

  def test_username_change_cooldown_too_short():
    import username_change_log
    from datetime import timedelta
    username, engine, session_ = setup_db()
    session_.add(username(username='Alice', timestamp=None))
    session_.commit()
    session_.close()
    cooldown_time = timedelta(minutes=0.1)
    assert username_change_log.is_cooldown('Alice') == False

  def run_tests():
    test_username_change_cooldown()
    test_username_change_cooldown_too_short()

  run_tests()
