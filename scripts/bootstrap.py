"""Generate local credentials without overwriting an existing .env."""
import secrets
from pathlib import Path

target = Path(__file__).resolve().parents[1] / ".env"
if not target.exists():
    target.write_text(f"ADMIN_PASSWORD={secrets.token_urlsafe(18)}\nVIEWER_PASSWORD={secrets.token_urlsafe(18)}\n"
                      "DATABASE_URL=sqlite:///data/fitness.db\nBACKEND_URL=http://127.0.0.1:8000\nSEED_DEMO=1\n", encoding="utf-8")
    print("Created .env. Local passwords are in that file; never commit it.")
else:
    print("Existing .env preserved.")
