import uuid
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import UploadFile

    from utils.config import Config


class PathOutsideAppRootError(ValueError):
    def __init__(self, file_path: str):
        self.file_path = file_path
        super().__init__(f"File path {file_path} resolves outside application root")


class ImageValidationError(ValueError):
    """Raised when image file validation fails."""


class FileUtil:
    APP_ROOT = Path("/app")
    FILES_DIR = APP_ROOT / "files"
    IMAGES_DIR = FILES_DIR / "images"

    @staticmethod
    def get_image_directory(config: "Config | None" = None) -> Path:
        """Get the image directory path based on environment.

        Args:
            config: Config object to determine environment

        Returns:
            Path to image directory (includes /benchmark for testing environment)
        """
        base_dir = FileUtil.IMAGES_DIR

        if config and config.environment == "testing":
            return base_dir / "benchmark"

        return base_dir

    @staticmethod
    def save_image_file(
        image_data: bytes,
        filename: str,
        config: "Config | None" = None,
    ) -> tuple[str, str]:
        """Save image file and return both absolute path and url.

        Args:
            image_data: Image bytes data
            filename: Filename with extension
            config: Config object to determine environment

        Returns:
            Tuple of (absolute_path, url)
            - absolute_path: Full filesystem path like /app/files/images/xxx.png
            - url: Relative path for API like files/images/xxx.png
        """
        # Generate unique filename
        random_filename = FileUtil.generate_random_filename(
            Path(filename).suffix.lstrip("."),
        )

        # Get target directory
        image_dir = FileUtil.get_image_directory(config)
        image_dir.mkdir(parents=True, exist_ok=True)

        # Save file
        absolute_path = image_dir / random_filename
        absolute_path.write_bytes(image_data)

        # Generate URL (relative path from /app)
        url = FileUtil.absolute_to_url(str(absolute_path))

        return str(absolute_path), url

    @staticmethod
    def absolute_to_url(absolute_path: str) -> str:
        """Convert absolute filesystem path to URL (relative path).

        Args:
            absolute_path: Full path like /app/files/images/xxx.png

        Returns:
            URL like files/images/xxx.png
        """
        path = Path(absolute_path).resolve()

        # Remove /app prefix
        try:
            relative = path.relative_to(FileUtil.APP_ROOT)
            return str(relative).replace("\\", "/")
        except ValueError:
            # If path is not under /app, return as-is but log warning
            return str(path).replace("\\", "/")

    @staticmethod
    def url_to_absolute(url: str) -> str:
        """Convert URL (relative path) to absolute filesystem path.

        Args:
            url: URL like files/images/xxx.png or /files/images/xxx.png

        Returns:
            Absolute path like /app/files/images/xxx.png
        """
        # Remove leading slash if present
        clean_url = url.lstrip("/")

        # Combine with app root
        absolute_path = FileUtil.APP_ROOT / clean_url

        return str(absolute_path.resolve())

    @staticmethod
    def delete_file(file_path: str) -> None:
        """Delete a file if it exists.

        Args:
            file_path: Can be either absolute path or URL (relative path)
        """
        try:
            # Convert to absolute path if it's a URL
            path = Path(file_path)
            if not path.is_absolute():
                file_path = FileUtil.url_to_absolute(file_path)

            path = Path(file_path)
            if path.exists():
                path.unlink()
        except FileNotFoundError:
            pass

    @staticmethod
    def delete_files(temp_files: list[str]) -> None:
        """Delete temporary files."""
        for temp_file in temp_files:
            FileUtil.delete_file(temp_file)

    @staticmethod
    def get_absolute_path(file_path: str) -> str:
        """Get the absolute path of a file.

        If file_path is relative, it will be resolved relative to the application root (/app).
        If file_path is already absolute and exists, return it directly (for benchmark PDFs).
        """
        path = Path(file_path)

        # If already absolute and exists, return it directly (benchmark case)
        if path.is_absolute():
            if path.exists():
                return str(path.resolve())
            # If absolute but doesn't exist, still resolve it
            return str(path.resolve())

        # For relative paths, combine with app root and resolve
        app_root = Path("/app")
        absolute_path = (app_root / path).resolve()

        # Basic security check to prevent directory traversal
        try:
            absolute_path.relative_to(app_root)
        except ValueError:
            # Path is outside app root, which might be a security issue
            raise PathOutsideAppRootError(file_path) from None

        return str(absolute_path)

    @staticmethod
    def generate_random_filename(extension: str) -> str:
        """Generate a random filename with the given extension."""
        random_name = str(uuid.uuid4())
        return f"{random_name}.{extension.lstrip('.')}"

    @staticmethod
    async def save_uploaded_image(
        file: "UploadFile | bytes",
        config: "Config | None" = None,
        *,
        filename: str | None = None,
        skip_validation: bool = False,
    ) -> str:
        """Save uploaded image file and return URL.

        Args:
            file: UploadFile object or raw bytes data
            config: Config object to determine environment
            filename: Required when file is bytes, optional for UploadFile
            skip_validation: Skip file size and type validation (useful for internal operations)

        Returns:
            URL like files/images/xxx.png

        Raises:
            ImageValidationError: If validation fails
        """
        allowed_extensions = {".png", ".jpg", ".jpeg"}
        max_file_size = 10 * 1024 * 1024  # 10MB

        # Extract image data and filename
        if isinstance(file, bytes):
            if not filename:
                msg = "處理 bytes 資料時必須提供檔案名稱"
                raise ImageValidationError(msg)

            image_data = file
            image_filename = filename
        else:
            # Handle UploadFile
            if not file.filename:
                msg = "檔案名稱不能為空"
                raise ImageValidationError(msg)

            image_filename = file.filename
            image_data = await file.read()

        # Validation
        if not skip_validation:
            # Check file extension
            file_extension = Path(image_filename).suffix.lower()
            if file_extension not in allowed_extensions:
                msg = f"不支援的檔案格式。僅支援: {', '.join(allowed_extensions)}"
                raise ImageValidationError(msg)

            # Check file size
            if len(image_data) > max_file_size:
                msg = f"檔案大小超過限制 ({max_file_size // (1024 * 1024)}MB)"
                raise ImageValidationError(msg)

        # Save and return URL
        _, url = FileUtil.save_image_file(image_data, image_filename, config)
        return url
