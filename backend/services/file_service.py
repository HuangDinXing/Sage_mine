import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from utils.config import Config


class FileService:
    """Service for handling file operations."""

    def __init__(self, config: Config):
        self.base_upload_dir = Path("/app/files")

        # Use benchmark subdirectory for testing environment
        if config and config.environment == "testing":
            self.image_dir = self.base_upload_dir / "images" / "benchmark"
        else:
            self.image_dir = self.base_upload_dir / "images"

        self.allowed_extensions = {".png", ".jpg", ".jpeg"}
        self.max_file_size = 10 * 1024 * 1024  # 10MB

        # Ensure directories exist
        self.image_dir.mkdir(parents=True, exist_ok=True)

    def validate_image_file(self, file: UploadFile) -> None:
        """Validate uploaded image file."""
        if not file.filename:
            msg = "檔案名稱不能為空"
            raise ValueError(msg)

        # Check file extension
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in self.allowed_extensions:
            msg = f"不支援的檔案格式。僅支援: {', '.join(self.allowed_extensions)}"
            raise ValueError(
                msg,
            )

        # Check file size
        if hasattr(file, "size") and file.size and file.size > self.max_file_size:
            msg = f"檔案大小超過限制 ({self.max_file_size // (1024 * 1024)}MB)"
            raise ValueError(
                msg,
            )

    def generate_filename(self, original_filename: str) -> str:
        """Generate a unique filename with UUID."""
        file_extension = Path(original_filename).suffix.lower()
        return f"{uuid.uuid4()}{file_extension}"

    async def save_image(
        self,
        file: UploadFile | bytes,
        filename: str | None = None,
        skip_size_check: bool = False,
    ) -> str:
        """Save uploaded image and return the file path.

        Args:
            file: UploadFile object or raw bytes data
            filename: Optional filename for bytes data
            skip_size_check: Skip file size validation (useful for base64 images)
        """
        if isinstance(file, bytes):
            # Handle raw bytes data
            if not filename:
                msg = "處理 bytes 資料時必須提供檔案名稱"
                raise ValueError(msg)

            if not skip_size_check:
                # Check file size for bytes data
                if len(file) > self.max_file_size:
                    msg = f"檔案大小超過限制 ({self.max_file_size // (1024 * 1024)}MB)"
                    raise ValueError(
                        msg,
                    )

                # Validate filename extension
                file_extension = Path(filename).suffix.lower()
                if file_extension not in self.allowed_extensions:
                    msg = f"不支援的檔案格式。僅支援: {', '.join(self.allowed_extensions)}"
                    raise ValueError(
                        msg,
                    )

            generated_filename = self.generate_filename(filename)
            file_path = self.image_dir / generated_filename

            # Save bytes data
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(file)
        else:
            # Handle UploadFile object
            if not skip_size_check:
                self.validate_image_file(file)

            generated_filename = self.generate_filename(file.filename)
            file_path = self.image_dir / generated_filename

            # Save file
            async with aiofiles.open(file_path, "wb") as f:
                content = await file.read()
                if not skip_size_check and len(content) > self.max_file_size:
                    msg = f"檔案大小超過限制 ({self.max_file_size // (1024 * 1024)}MB)"
                    raise ValueError(
                        msg,
                    )
                await f.write(content)

        # Return relative path for storage in database
        # Include 'benchmark' subdirectory if in testing environment
        relative_path = str(file_path.relative_to(self.base_upload_dir))
        return relative_path.replace("\\", "/")  # Ensure forward slashes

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
