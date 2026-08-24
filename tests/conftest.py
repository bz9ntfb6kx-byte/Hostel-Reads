import os

import pytest

os.environ["NIVAAS_TESTING"] = "1"


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("NIVAAS_INSTANCE", str(tmp_path))
    from nivaas import create_app
    from scripts.seed import populate

    application = create_app()
    with application.app_context():
        populate(application)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()
