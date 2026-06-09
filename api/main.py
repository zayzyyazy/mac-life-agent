"""
Legacy entrypoint — prefer api_server.py on 127.0.0.1:8787.

  uvicorn api_server:app --host 127.0.0.1 --port 8787
"""
from api_server import app  # noqa: F401
