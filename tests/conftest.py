import os
import sys

import pytest

sys.path.append(os.getcwd())
from app import create_app, db
from app.utils.init_db import create_user_test
from config import config


def _create_test_app(database_path):
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("FLASKENV", "testing")
        patch.setattr(config["testing"], "SQLALCHEMY_DATABASE_URI", f"sqlite:///{database_path}")
        app = create_app()

    app.config.update({
        "TESTING": True,
        "SERVER_NAME": f"{app.config.get('FLASK_URL')}:{app.config.get('FLASK_PORT')}"
    })
    return app


@pytest.fixture(scope="session")
def test_database_path(tmp_path_factory):
    database_path = tmp_path_factory.mktemp("database") / "test.sqlite"
    app = _create_test_app(database_path)
    with app.app_context():
        try:
            db.create_all()
            create_user_test()
        finally:
            db.session.remove()
            db.engine.dispose()
    return database_path


@pytest.fixture
def app(test_database_path, monkeypatch):
    app = _create_test_app(test_database_path)
    with app.app_context():
        engines = db.engines
        engine = db.engine

    try:
        # Closing the connection rolls back the outer transaction after each test.
        with engine.connect() as connection, monkeypatch.context() as patch:
            # SQLite needs an explicit BEGIN to keep the first savepoint inside the transaction.
            connection.exec_driver_sql("BEGIN")
            patch.setitem(engines, None, connection)
            # Application commits release their savepoint so later requests can see the changes.
            patch.setitem(db.session.session_factory.kw, "join_transaction_mode", "create_savepoint")
            yield app
    finally:
        engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()
