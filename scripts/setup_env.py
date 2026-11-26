"""Generate a local Compose configuration once, without echoing secrets."""

import secrets
from pathlib import Path

if __name__ == "__main__":
    path = Path(".env")
    if not path.exists():
        with path.open("x", encoding="utf8") as file:
            for line in Path(".env.example").read_text(encoding="utf8").splitlines():
                if line in {"POSTGRES_PASSWORD=", "JWT_SECRET="}:
                    line += secrets.token_hex(32)
                file.write(line + "\n")
    print("Configuration .env disponible.")
