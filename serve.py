#!/usr/bin/env python3
import os

from webapp.env import load_env

load_env()

from waitress import serve
from app import app


if __name__ == "__main__":
    serve(
        app,
        host=os.environ.get("CHAOXING_HOST", "0.0.0.0"),
        port=int(os.environ.get("CHAOXING_PORT", "8000")),
        threads=4,
        channel_timeout=120,
    )
