import base64
from pathlib import Path
from urllib.parse import urlparse

import httpx

from utils.error_handler import handle_errors
from utils.file_util import FileUtil, PathOutsideAppRootError


class ImageReader:
    async def get_image_by_path(self, path_or_url: str) -> str:
        # Check if the input is an HTTP/HTTPS URL
        parsed_url = urlparse(path_or_url)
        if parsed_url.scheme in ("http", "https"):
            return await self.__fetch_image_from_url(path_or_url)

        base64_img = self.__read_image_from_path(path_or_url)

        return f"data:image/png;base64,{base64_img}"

    @handle_errors(
        {
            httpx.TimeoutException: "圖片讀取逾時, 請稍後再試",
            httpx.HTTPStatusError: "圖片讀取失敗, 無法存取圖片",
            httpx.RequestError: "圖片讀取失敗, 網路連線錯誤",
        },
        default_message="讀取圖片檔案時發生未預期的錯誤",
    )
    async def __fetch_image_from_url(self, url: str) -> str:
        """Fetch image from HTTP/HTTPS URL and return base64 encoded data."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            image_data = response.content
            return base64.b64encode(image_data).decode("utf-8")

    @handle_errors(
        {
            FileNotFoundError: "找不到指定的圖片檔案",
            PathOutsideAppRootError: "圖片路徑不合法",
            PermissionError: "沒有權限讀取圖片檔案",
        },
        default_message="讀取圖片檔案時發生未預期的錯誤",
    )
    def __read_image_from_path(self, path: str) -> str:
        """Read image from local file path and return base64 encoded data."""

        # Handle paths starting with /files/images by prepending /app
        if path.startswith("/files/images"):
            path = f"/app{path}"

        absolute_path = FileUtil.get_absolute_path(path)
        image_path = Path(absolute_path).resolve()

        allowed_dir = Path("/app/files/images").resolve()

        if not image_path.is_relative_to(allowed_dir) or not image_path.exists():
            raise FileNotFoundError

        with image_path.open("rb") as f:
            image_data = f.read()

        return base64.b64encode(image_data).decode("utf-8")
