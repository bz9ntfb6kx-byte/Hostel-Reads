from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def instance_dir() -> Path:
    return Path(os.environ.get("NIVAAS_INSTANCE", BASE_DIR / "instance"))


class Config:
    SECRET_KEY = "nivaas-hostel-library-dev-key"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    LOAN_DAYS = 14
    LIBRARIAN_USERNAME = "desk"
    LIBRARIAN_PASSWORD = "nivaas214"

    @classmethod
    def apply(cls, app) -> Path:
        folder = instance_dir()
        folder.mkdir(parents=True, exist_ok=True)
        app.config.from_object(cls)
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{folder / 'public.db'}"
        app.config["SQLALCHEMY_BINDS"] = {
            "public": f"sqlite:///{folder / 'public.db'}",
            "admin": f"sqlite:///{folder / 'admin.db'}",
        }
        if os.environ.get("NIVAAS_TESTING"):
            app.config["TESTING"] = True
            app.config["WTF_CSRF_ENABLED"] = False
        return folder
