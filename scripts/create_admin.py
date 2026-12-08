import asyncio
from app.db.session import AsyncSessionLocal
from app.models.admin import Admin
from app.core.security import get_password_hash


async def create_admin():
    username = input("Admin username: ")
    password = input("Admin password: ")
    role = input("Role (admin/viewer) [admin]: ").strip() or "admin"

    async with AsyncSessionLocal() as db:
        admin = Admin(
            username=username,
            password_hash=get_password_hash(password),
            role=role,
        )
        db.add(admin)
        await db.commit()
        print(f"Admin '{username}' created successfully.")


if __name__ == "__main__":
    asyncio.run(create_admin())
