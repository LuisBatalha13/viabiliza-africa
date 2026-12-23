import sys, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
load_dotenv(override=False)

from app.config import Config
from app.di.container import build_container

cfg = Config()
c = build_container(cfg)

users = c.user_repository.find_all(limit=10)
print(f"Total users found: {len(users)}")
for u in users:
    print(f"ID: {u.id}, Email: {u.email}, Role: {u.role}, Active: {u.is_active}, HasPass: {bool(u.password_hash)}")
