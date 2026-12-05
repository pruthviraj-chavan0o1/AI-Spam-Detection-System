
"""MySQL access layer: connection pool + parameterised query helpers.

Rules for all code that uses this module:
  * ALWAYS pass values through `params` (%s placeholders). Never build SQL
    with f-strings or string concatenation.
  * Every query on user data must include `user_id = %s`.
"""
import logging
from contextlib import contextmanager

from mysql.connector import Error as MySQLError
from mysql.connector import pooling

from config import Config

logger = logging.getLogger(__name__)
_pool = None


class DatabaseError(Exception):
    """Generic database failure. Safe to show to callers: no SQL, no parameters."""

    def __init__(self, message: str = "Database error", errno: int | None = None):
        super().__init__(message)
        self.errno = errno


def _get_pool() -> pooling.MySQLConnectionPool:
    global _pool
    if _pool is None:
        Config.require("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")
        try:
            _pool = pooling.MySQLConnectionPool(
                pool_name="spam_pool",
                pool_size=Config.DB_POOL_SIZE,
                pool_reset_session=True,
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                database=Config.DB_NAME,
                charset="utf8mb4",
                collation="utf8mb4_unicode_ci",
                time_zone="+00:00",
                connection_timeout=10,
                autocommit=False,
            )
        except MySQLError as exc:
            logger.error("Could not create DB pool (errno=%s)", exc.errno)
            raise DatabaseError("Database unavailable", exc.errno) from exc
    return _pool


@contextmanager
def transaction(commit: bool = True):
    """Yield a dict cursor inside one transaction.

    Commits on success and rolls back on any error. Use commit=False to run
    statements and ALWAYS roll back afterwards (used by tests).
    """
    try:
        conn = _get_pool().get_connection()
    except MySQLError as exc:
        logger.error("Could not get DB connection (errno=%s)", exc.errno)
        raise DatabaseError("Database unavailable", exc.errno) from exc

    cursor = conn.cursor(dictionary=True)
    try:
        yield cursor
        if commit:
            conn.commit()
        else:
            conn.rollback()
    except MySQLError as exc:
        conn.rollback()
        logger.error("Database operation failed (errno=%s)", exc.errno)
        raise DatabaseError("Database operation failed", exc.errno) from exc
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def fetch_all(sql: str, params: tuple | dict | None = None) -> list[dict]:
    with transaction() as cur:
        cur.execute(sql, params or ())
        return cur.fetchall()


def fetch_one(sql: str, params: tuple | dict | None = None) -> dict | None:
    with transaction() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone()


def execute(sql: str, params: tuple | dict | None = None) -> tuple[int, int]:
    """Run INSERT/UPDATE/DELETE. Returns (last_insert_id, rows_affected)."""
    with transaction() as cur:
        cur.execute(sql, params or ())
        return cur.lastrowid, cur.rowcount
    