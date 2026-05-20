import os
import asyncio
import aiofiles
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
from config import config
from database import db_manager


class StorageManager:
    def __init__(self):
        self.upload_folder = Path(config.UPLOAD_FOLDER)
        self._ensure_upload_dir()

    def _ensure_upload_dir(self):
        self.upload_folder.mkdir(parents=True, exist_ok=True)

    async def save_file(self, file_data, filename: str, file_size: int = 0) -> str:
        safe_filename = self._sanitize_filename(filename)
        file_path = self.upload_folder / safe_filename
        
        counter = 1
        while file_path.exists():
            name, ext = os.path.splitext(safe_filename)
            new_name = f"{name}_{counter}{ext}"
            file_path = self.upload_folder / new_name
            counter += 1
        
        CHUNK_SIZE = 64 * 1024
        
        actual_size = 0
        async with aiofiles.open(str(file_path), 'wb') as f:
            while True:
                chunk = await file_data.read(CHUNK_SIZE)
                if not chunk:
                    break
                await f.write(chunk)
                actual_size += len(chunk)
        
        saved_name = file_path.name
        stat = file_path.stat()
        final_size = stat.st_size if file_size == 0 else file_size
        
        await asyncio.to_thread(
            db_manager.add_file, saved_name, final_size, stat.st_mtime
        )
        
        return saved_name

    def _sanitize_filename(self, filename: str) -> str:
        safe_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-() ")
        filename = filename.replace("/", "_").replace("\\", "_")
        return "".join(c if c in safe_chars else "_" for c in filename)

    async def get_file_list(self, page: int = 1, page_size: int = 20, 
                      sort_by: str = "upload_time", sort_order: str = "desc") -> Dict[str, Any]:
        return await asyncio.to_thread(
            db_manager.get_files_paginated,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order
        )

    async def delete_file(self, filename: str) -> bool:
        safe_filename = self._sanitize_filename(filename)
        file_path = self.upload_folder / safe_filename
        
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
            await asyncio.to_thread(db_manager.delete_file, safe_filename)
            return True
        
        await asyncio.to_thread(db_manager.delete_file, safe_filename)
        return False

    def get_file_path(self, filename: str) -> Path:
        safe_filename = self._sanitize_filename(filename)
        return self.upload_folder / safe_filename

    def format_size(self, size: int) -> str:
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} PB"

    def format_time(self, timestamp: float) -> str:
        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    async def sync_database(self) -> int:
        return await asyncio.to_thread(
            db_manager.sync_with_filesystem, str(self.upload_folder)
        )


storage_manager = StorageManager()
