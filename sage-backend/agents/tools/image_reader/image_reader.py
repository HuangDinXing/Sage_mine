import base64
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import cv2
import httpx
import numpy as np
from dependency_injector.wiring import Provide, inject
from numpy.typing import NDArray

from core.containers import ApplicationContainer
from utils.error_handler import handle_errors
from utils.file_util import FileUtil, PathOutsideAppRootError


class ImageReader:
    async def get_image_bytes(self, path_or_url: str) -> bytes:
        """Get image as raw bytes.

        Args:
            path_or_url: Local file path or HTTP/HTTPS URL to the image.

        Returns:
            bytes: Raw image data in bytes.

        Raises:
            FileNotFoundError: Image file not found.
            PathOutsideAppRootError: Invalid image path.
            PermissionError: No permission to read image file.
            httpx.TimeoutException: Image fetch timeout.
            httpx.HTTPStatusError: Failed to fetch image.
            httpx.RequestError: Network connection error.
        """
        # Check if the input is an HTTP/HTTPS URL
        parsed_url = urlparse(path_or_url)
        if parsed_url.scheme in ("http", "https"):
            return await self.__fetch_image_from_url(path_or_url)

        return await self.__read_image_from_path(path_or_url)

    async def get_image_base64(self, path_or_url: str) -> str:
        """Get image as base64 encoded data URL (for backward compatibility).

        Args:
            path_or_url: Local file path or HTTP/HTTPS URL to the image.

        Returns:
            str: Base64 encoded image with data URL prefix.

        Raises:
            Same exceptions as get_image_bytes method.
        """
        image_bytes = await self.get_image_bytes(path_or_url)
        base64_data = base64.b64encode(image_bytes).decode("utf-8")
        return f"data:image/png;base64,{base64_data}"

    @handle_errors(
        {
            httpx.TimeoutException: "圖片讀取逾時, 請稍後再試",
            httpx.HTTPStatusError: "圖片讀取失敗, 無法存取圖片",
            httpx.RequestError: "圖片讀取失敗, 網路連線錯誤",
        },
        default_message="讀取圖片檔案時發生未預期的錯誤",
    )
    @inject
    async def __fetch_image_from_url(
        self,
        url: str,
        http_client: httpx.AsyncClient = Provide[ApplicationContainer.http_client],
    ) -> bytes:
        """Fetch image from HTTP/HTTPS URL and return raw bytes."""
        response = await http_client.get(url)
        response.raise_for_status()
        return response.content

    @handle_errors(
        {
            FileNotFoundError: "找不到指定的圖片檔案",
            PathOutsideAppRootError: "圖片路徑不合法",
            PermissionError: "沒有權限讀取圖片檔案",
        },
        default_message="讀取圖片檔案時發生未預期的錯誤",
    )
    async def __read_image_from_path(self, path: str) -> bytes:
        """Read image from local file path and return raw bytes."""

        # Convert URL to absolute path if needed
        if not Path(path).is_absolute():
            absolute_path = FileUtil.url_to_absolute(path)
        else:
            absolute_path = path

        image_path = Path(absolute_path).resolve()

        allowed_dir = FileUtil.IMAGES_DIR.resolve()

        if not image_path.is_relative_to(allowed_dir) or not image_path.exists():
            raise FileNotFoundError

        with image_path.open("rb") as f:
            return f.read()

    async def get_image_as_numpy(self, path_or_url: str) -> NDArray[Any]:
        """Get image as numpy array for processing.

        Args:
            path_or_url: Local file path or HTTP/HTTPS URL to the image.

        Returns:
            np.ndarray: Image as numpy array in BGR format (OpenCV default).

        Raises:
            Same exceptions as get_image_bytes method.
            ValueError: If image decoding fails.
        """
        # Get raw image bytes
        image_bytes = await self.get_image_bytes(path_or_url)

        # Convert bytes to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)

        result: NDArray[Any] | None = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if result is None:
            error_msg = f"Failed to decode image from {path_or_url}"
            raise ValueError(error_msg)

        return result
