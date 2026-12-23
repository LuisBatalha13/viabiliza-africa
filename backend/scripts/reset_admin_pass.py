import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
load_dotenv(override=False)

from app.config import Config
from app.di.container import build_container

cfg = Config()
c = build_container(cfg)

u = c.user_repository.find_by_email('admin@viabiliza.africa')
print("Current user:", u.email, u.id)
new_hash = c.password_hasher.hash('SenhaSegura123')
c.user_repository.update(u.id, password_hash=new_hash)
print("Password successfully reset to SenhaSegura123!")
verify = c.password_hasher.verify('SenhaSegura123', new_hash)
print("Verified locally:", verify)
