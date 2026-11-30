import os
from pathlib import Path

from webapp.env import load_env

load_env()

root = Path(__file__).resolve().parent
worker_tmp_dir = str(root / "var")
bind = f"{os.environ.get('CHAOXING_HOST', '0.0.0.0')}:{os.environ.get('CHAOXING_PORT', '8000')}"
workers = 1
threads = 4
worker_class = "gthread"
timeout = 120
graceful_timeout = 30
keepalive = 5
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
capture_output = True
