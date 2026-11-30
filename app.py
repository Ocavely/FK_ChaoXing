"""Chaoxing WebUI WSGI and direct-run entry point."""
import os

from webapp.env import load_env

load_env()

from webapp import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("CHAOXING_HOST", "0.0.0.0"),
        port=int(os.environ.get("CHAOXING_PORT", "8000")),
        debug=False,
    )
