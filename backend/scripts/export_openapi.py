import json
import os
from pathlib import Path

os.environ.setdefault("SMS_DATABASE_URL", "sqlite+pysqlite://")
os.environ.setdefault("SMS_JWT_SECRET", "openapi-export-only-secret-long-enough")

from app.main import app


output = Path(__file__).resolve().parents[1] / "openapi.json"
output.write_text(
    json.dumps(app.openapi(), indent=2, sort_keys=False),
    encoding="utf-8",
)
print(output)
