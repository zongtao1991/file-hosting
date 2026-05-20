import sqlite3
import os
from pathlib import Path
from contextlib import contextmanager
from typing import List, Dict, Any, Optional
from config import config


SORT_COLUMN_MAP = {
    "name": "name",
    "size": "size",
    "upload_time": "upload_time"
}

ORDER_DIRECTION_MAP = {
    "asc": "ASC",
    "desc": "DESC"
}


class DatabaseManager:
    def __init__(self):
        self.db_path = Path(config.DATABASE_PATH)
        self._ensure_db_dir()
        self._init_db()

    def _ensure_db_dir(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _init_db(self):
        with self.get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    size INTEGER NOT NULL DEFAULT 0,
                    upload_time REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('CREATE INDEX IF NOT EXISTS idx_files_name ON files(name)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_files_size ON files(size)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_files_upload_time ON files(upload_time)')
            conn.commit()

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def add_file(self, name: str, size: int, upload_time: float) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute('''
                INSERT OR REPLACE INTO files (name, size, upload_time)
                VALUES (?, ?, ?)
            ''', (name, size, upload_time))
            conn.commit()
            return cursor.lastrowid

    def delete_file(self, name: str) -> bool:
        with self.get_connection() as conn:
            cursor = conn.execute('DELETE FROM files WHERE name = ?', (name,))
            conn.commit()
            return cursor.rowcount > 0

    def get_file_count(self) -> int:
        with self.get_connection() as conn:
            cursor = conn.execute('SELECT COUNT(*) FROM files')
            return cursor.fetchone()[0]

    def get_files_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "upload_time",
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        sort_column = SORT_COLUMN_MAP.get(sort_by, "upload_time")
        order_direction = ORDER_DIRECTION_MAP.get(sort_order.lower(), "DESC")
        
        with self.get_connection() as conn:
            total_cursor = conn.execute('SELECT COUNT(*) FROM files')
            total = total_cursor.fetchone()[0]
            
            total_pages = (total + page_size - 1) // page_size if page_size > 0 else 1
            
            if page < 1:
                page = 1
            if page > total_pages and total_pages > 0:
                page = 1
            
            offset = (page - 1) * page_size
            
            query = f'''
                SELECT name, size, upload_time
                FROM files
                ORDER BY {sort_column} {order_direction}
                LIMIT ? OFFSET ?
            '''
            
            cursor = conn.execute(query, (page_size, offset))
            rows = cursor.fetchall()
            
            files = []
            for row in rows:
                files.append({
                    "name": row["name"],
                    "size": row["size"],
                    "upload_time": row["upload_time"]
                })
            
            return {
                "files": files,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "sort_by": sort_by,
                "sort_order": sort_order
            }

    def sync_with_filesystem(self, upload_folder: str) -> int:
        upload_path = Path(upload_folder)
        if not upload_path.exists():
            return 0
        
        with self.get_connection() as conn:
            cursor = conn.execute('SELECT name FROM files')
            db_files = set(row["name"] for row in cursor.fetchall())
            
            fs_files = set()
            new_files_count = 0
            
            for entry in upload_path.iterdir():
                if entry.is_file():
                    fs_files.add(entry.name)
                    
                    if entry.name not in db_files:
                        stat = entry.stat()
                        conn.execute('''
                            INSERT INTO files (name, size, upload_time)
                            VALUES (?, ?, ?)
                        ''', (entry.name, stat.st_size, stat.st_mtime))
                        new_files_count += 1
            
            files_to_delete = db_files - fs_files
            for filename in files_to_delete:
                conn.execute('DELETE FROM files WHERE name = ?', (filename,))
            
            conn.commit()
            return new_files_count + len(files_to_delete)


db_manager = DatabaseManager()
