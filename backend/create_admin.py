"""Promote an existing registered account from a trusted local shell."""
import argparse
from backend.db.session import SessionLocal
from backend.repositories.base import UserRepository

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    args = parser.parse_args()
    with SessionLocal() as db:
        user = UserRepository(db).get_by_email(args.email.strip().lower())
        if not user:
            parser.error("Register this email first.")
        user.role = "admin"
        db.commit()
        print("Administrator role assigned. Sign in again.")

if __name__ == "__main__":
    main()
