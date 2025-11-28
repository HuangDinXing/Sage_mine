import uuid
from pathlib import Path


class PathOutsideAppRootError(ValueError):
    def __init__(self, file_path: str):
        self.file_path = file_path
        super().__init__(f"File path {file_path} resolves outside application root")


class FileUtil:
    @staticmethod
    def delete_file(file_path: str) -> None:
        """Delete a file if it exists."""
        try:
            if Path(file_path).exists():
                Path(file_path).unlink()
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
