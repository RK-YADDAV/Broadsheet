from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from backend.core.db.postgres import AsyncSessionLocal, UserConstitution

ROOT_DIR = Path(__file__).resolve().parents[3]


async def load_mock(file_path: Path | None = None) -> None:
    async with AsyncSessionLocal() as session:
        path = file_path or (ROOT_DIR / "mock_db_pnc.json")
        if not path.exists():
            print(f"PNC mock file not found at: {path}")
            return

        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        for user_data in data:
            stmt = insert(UserConstitution).values(
                user_id=user_data["user_id"],
                constitution=user_data,
            )
            # Update if exists
            stmt = stmt.on_conflict_do_update(
                index_elements=["user_id"],
                set_={"constitution": stmt.excluded.constitution},
            )
            await session.execute(stmt)

        await session.commit()
        print("Mock user loaded successfully!")


if __name__ == "__main__":
    asyncio.run(load_mock())
