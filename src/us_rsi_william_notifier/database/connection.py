"""Database connection with SSH tunnel support using paramiko."""

import atexit
from contextlib import contextmanager
from typing import Optional, Generator

import psycopg2
from psycopg2.extensions import connection as PgConnection
from sshtunnel import SSHTunnelForwarder

from ..core.config import (
    SSH_HOST,
    SSH_PORT,
    SSH_USER,
    SSH_KEY_PATH,
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD,
)
from ..core.logger import logger


class DatabaseConnection:
    """Manages PostgreSQL connection via SSH tunnel."""

    _instance: Optional["DatabaseConnection"] = None
    _tunnel: Optional[SSHTunnelForwarder] = None
    _connection: Optional[PgConnection] = None

    def __new__(cls) -> "DatabaseConnection":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, "_initialized"):
            self._initialized = True
            atexit.register(self.close)

    def _create_tunnel(self) -> SSHTunnelForwarder:
        """Create SSH tunnel to database server."""
        if not all([SSH_HOST, SSH_USER, SSH_KEY_PATH]):
            raise ValueError("SSH configuration incomplete. Check SSH_HOST, SSH_USER, SSH_KEY_PATH")

        logger.info(f"Creating SSH tunnel to {SSH_HOST}:{SSH_PORT}")

        tunnel = SSHTunnelForwarder(
            (SSH_HOST, SSH_PORT),
            ssh_username=SSH_USER,
            ssh_pkey=SSH_KEY_PATH,  # Pass path directly, let sshtunnel handle key loading
            remote_bind_address=(DB_HOST, DB_PORT),
            local_bind_address=("127.0.0.1", 0),  # Auto-assign local port
            allow_agent=False,
            host_pkey_directories=[],
        )
        tunnel.start()

        logger.info(f"SSH tunnel established. Local port: {tunnel.local_bind_port}")
        return tunnel

    def connect(self) -> PgConnection:
        """Get database connection (creates if needed)."""
        if self._connection is not None and not self._connection.closed:
            return self._connection

        # Create SSH tunnel if needed
        if self._tunnel is None or not self._tunnel.is_active:
            self._tunnel = self._create_tunnel()

        # Connect to PostgreSQL through tunnel
        logger.info(f"Connecting to PostgreSQL database: {DB_NAME}")

        self._connection = psycopg2.connect(
            host="127.0.0.1",
            port=self._tunnel.local_bind_port,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        self._connection.autocommit = False

        logger.info("Database connection established")
        return self._connection

    def close(self):
        """Close connection and tunnel."""
        if self._connection is not None:
            try:
                self._connection.close()
                logger.info("Database connection closed")
            except Exception as e:
                logger.error(f"Error closing database connection: {e}")
            self._connection = None

        if self._tunnel is not None:
            try:
                self._tunnel.stop()
                logger.info("SSH tunnel closed")
            except Exception as e:
                logger.error(f"Error closing SSH tunnel: {e}")
            self._tunnel = None

    @contextmanager
    def cursor(self) -> Generator:
        """Context manager for database cursor with auto-commit/rollback."""
        conn = self.connect()
        cur = conn.cursor()
        try:
            yield cur
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            cur.close()

    def execute(self, query: str, params: tuple = None) -> list:
        """Execute query and return results."""
        with self.cursor() as cur:
            cur.execute(query, params)
            if cur.description:
                return cur.fetchall()
            return []

    def execute_one(self, query: str, params: tuple = None) -> Optional[tuple]:
        """Execute query and return single result."""
        with self.cursor() as cur:
            cur.execute(query, params)
            if cur.description:
                return cur.fetchone()
            return None


# Global connection instance
_db_connection: Optional[DatabaseConnection] = None


def get_connection() -> DatabaseConnection:
    """Get the global database connection instance."""
    global _db_connection
    if _db_connection is None:
        _db_connection = DatabaseConnection()
    return _db_connection
