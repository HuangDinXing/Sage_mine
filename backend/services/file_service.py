import os
import uuid
from pathlib import Path
from typing import Optional, Union

import aiofiles
from fastapi import UploadFile

from services.base_service import BaseService


class FileService(BaseService):
    """Service for handling file operations."""

    def __init__(self):
        self.base_upload_dir = Path("/app/files")
        self.image_dir = self.base_upload_dir / "images"
        self.allowed_extensions = {".png", ".jpg", ".jpeg"}
        self.max_file_size = 10 * 1024 * 1024  # 10MB

        # Ensure directories exist
        self.image_dir.mkdir(parents=True, exist_ok=True)

    def validate_image_file(self, file: UploadFile) -> None:
        """Validate uploaded image file."""
        if not file.filename:
            raise ValueError("檔案名稱不能為空")

        # Check file extension
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in self.allowed_extensions:
            raise ValueError(
                f"不支援的檔案格式。僅支援: {', '.join(self.allowed_extensions)}"
            )

        # Check file size
        if hasattr(file, "size") and file.size and file.size > self.max_file_size:
            raise ValueError(
                f"檔案大小超過限制 ({self.max_file_size // (1024*1024)}MB)"
            )

    def generate_filename(self, original_filename: str) -> str:
        """Generate a unique filename with UUID."""
        file_extension = Path(original_filename).suffix.lower()
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        return unique_filename

    async def save_image(
        self,
        file: Union[UploadFile, bytes],
        filename: Optional[str] = None,
        skip_size_check: bool = False,
    ) -> str:
        """Save uploaded image and return the file path.

        Args:
            file: UploadFile object or raw bytes data
            filename: Optional filename for bytes data
            skip_size_check: Skip file size validation (useful for base64 images)
        """
        if isinstance(file, UploadFile):
            # Handle UploadFile object
            if not skip_size_check:
                self.validate_image_file(file)

            generated_filename = self.generate_filename(file.filename)
            file_path = self.image_dir / generated_filename

            # Save file
            async with aiofiles.open(file_path, "wb") as f:
                content = await file.read()
                if not skip_size_check and len(content) > self.max_file_size:
                    raise ValueError(
                        f"檔案大小超過限制 ({self.max_file_size // (1024*1024)}MB)"
                    )
                await f.write(content)

        elif isinstance(file, bytes):
            # Handle raw bytes data
            if not filename:
                raise ValueError("處理 bytes 資料時必須提供檔案名稱")

            if not skip_size_check:
                # Check file size for bytes data
                if len(file) > self.max_file_size:
                    raise ValueError(
                        f"檔案大小超過限制 ({self.max_file_size // (1024*1024)}MB)"
                    )

                # Validate filename extension
                file_extension = Path(filename).suffix.lower()
                if file_extension not in self.allowed_extensions:
                    raise ValueError(
                        f"不支援的檔案格式。僅支援: {', '.join(self.allowed_extensions)}"
                    )

            generated_filename = self.generate_filename(filename)
            file_path = self.image_dir / generated_filename

            # Save bytes data
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(file)

        else:
            raise ValueError("file 參數必須是 UploadFile 或 bytes 類型")

        # Return relative path for storage in database
        return f"images/{generated_filename}"

    async def delete_image(self, file_path: str) -> bool:
        """Delete image file."""
        try:
            full_path = self.base_upload_dir / file_path
            if full_path.exists():
                full_path.unlink()
                return True
            return False
        except Exception:
            return False

    def path_to_url(self, file_path: str) -> str:
        """Convert file path to URL."""
        if not file_path:
            return ""
        return f"/files/{file_path}"

    def url_to_path(self, url: str) -> str:
        """Convert URL back to file path."""
        if url.startswith("/files/"):
            return url[7:]  # Remove "/files/" prefix
        return url
