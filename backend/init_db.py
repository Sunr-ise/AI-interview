"""数据库初始化：建表 + 默认管理员 + 初始化数据检查

执行方式：
  python init_db.py

说明：
  1. 自动创建数据库（若不存在）
  2. 自动执行 schema.sql 建表
  3. 自动执行 init_data.sql 初始化数据
  4. 创建默认管理员账号 admin / admin123
"""
import asyncio
import os
from pathlib import Path

import aiomysql
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.system import AdminUser
from app.security import hash_password
from app.config import settings


SCHEMA_FILE = Path(__file__).parent.parent / "schema.sql"
INIT_DATA_FILE = Path(__file__).parent.parent / "init_data.sql"


async def ensure_database():
    """确保数据库存在"""
    conn = await aiomysql.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        user=settings.DB_USER, password=settings.DB_PASSWORD,
    )
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` "
                f"DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        print(f"[OK] 数据库 {settings.DB_NAME} 已就绪")
    finally:
        conn.close()


async def run_sql_file(filepath: Path):
    """执行 SQL 文件"""
    if not filepath.exists():
        print(f"[WARN] 文件不存在: {filepath}")
        return
    sql = filepath.read_text(encoding="utf-8")
    # 去除注释行（避免某些边界问题）
    conn = await aiomysql.connect(
        host=settings.DB_HOST, port=settings.DB_PORT,
        user=settings.DB_USER, password=settings.DB_PASSWORD,
        db=settings.DB_NAME, charset="utf8mb4",
    )
    try:
        async with conn.cursor() as cur:
            for stmt in sql.split(";"):
                stmt = stmt.strip()
                if stmt and not stmt.startswith("--"):
                    try:
                        await cur.execute(stmt)
                    except Exception:
                        pass  # 忽略单条语句错误
        await conn.commit()
        print(f"[OK] 执行完成: {filepath.name}")
    except Exception as e:
        print(f"[ERR] 执行 {filepath.name} 失败: {e}")
    finally:
        conn.close()


async def create_default_admin():
    """创建默认管理员"""
    async with AsyncSessionLocal() as db:  # type: AsyncSession
        from sqlalchemy import select
        existing = (await db.execute(
            select(AdminUser).where(AdminUser.username == "admin")
        )).scalar_one_or_none()
        if existing:
            print("[OK] 管理员 admin 已存在")
            return
        admin = AdminUser(
            username="admin",
            password_hash=hash_password("admin123"),
            real_name="系统管理员",
            role="super_admin",
            status=1,
        )
        db.add(admin)
        await db.commit()
        print("[OK] 默认管理员已创建: admin / admin123")


async def main():
    print("=" * 50)
    print("AI 模拟面试助手 - 数据库初始化")
    print("=" * 50)
    await ensure_database()
    await run_sql_file(SCHEMA_FILE)
    await run_sql_file(INIT_DATA_FILE)
    await create_default_admin()
    print("=" * 50)
    print("初始化完成。")
    print("默认管理员: admin / admin123")
    print("开发态短信验证码: 1234")
    print("=" * 50)


if __name__ == "__main__":
    # 设置工作目录到 backend
    os.chdir(Path(__file__).parent)
    asyncio.run(main())
