"""Create a new local demo configuration without overwriting credentials."""
from pathlib import Path
from secrets import token_hex

root = Path(__file__).resolve().parent
target = root / ".env"
if target.exists():
    raise SystemExit("Your .env already exists. No settings were changed.")

values = (root / ".env.example").read_text(encoding="utf-8")
values = values.replace("ADMIN_PASSWORD=replace-this", "ADMIN_PASSWORD=" + token_hex(12))
values = values.replace("replace-this", token_hex(16))
values = values.replace("replace-with-32-random-bytes-or-more", token_hex(32))
values = values.replace("DEMO_MODE=false", "DEMO_MODE=true")
with target.open("x", encoding="utf-8") as file:
    file.write(values)
print("Local .env created. Add GROQ_API_KEY. Find your generated ADMIN_PASSWORD there.")
