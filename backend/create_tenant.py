
"""Provision a tenant and owner account from a trusted operator environment.

Usage:
  python backend/create_tenant.py "Party World" owner@partyworld.lk "StrongPasswordHere"
Run with the same DATABASE_URL and APP_SECRET environment as the deployed app.
"""
import sys
from app.main import Base, engine, SessionLocal, Tenant, User, hash_password

def main():
    if len(sys.argv) != 4:
        raise SystemExit('Usage: python backend/create_tenant.py "Business Name" owner@email "Password"')
    name, email, password = sys.argv[1:]
    if len(password) < 12:
        raise SystemExit("Use a password with at least 12 characters.")
    Base.metadata.create_all(bind=engine)
    db=SessionLocal()
    try:
        if db.query(User).filter(User.email==email.lower()).first():
            raise SystemExit("That email is already registered.")
        tenant=Tenant(name=name.strip(),status="active")
        db.add(tenant); db.flush()
        db.add(User(tenant_id=tenant.id,name=name.strip()+" Owner",email=email.lower(),
                    password_hash=hash_password(password),role="owner"))
        db.commit()
        print(f"Created tenant {tenant.id}: {name} / owner: {email.lower()}")
    finally:
        db.close()

if __name__=="__main__":
    main()
