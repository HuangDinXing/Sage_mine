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


@handle_errors(
    {
        httpx.TimeoutException: "圖片讀取逾時, 請稍後再試",
        httpx.HTTPStatusError: "圖片讀取失敗, 無法存取圖片",
        httpx.RequestError: "圖片讀取失敗, 網路連線錯誤",
    },
    default_message="讀取圖片檔案時發生未預期的錯誤",
)
@inject
async def _fetch_image_from_url(
    url: str,
    http_client: httpx.AsyncClient = Provide[ApplicationContainer.http_client],
) -> bytes:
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
async def _read_image_from_path(path: str) -> bytes:
    absolute_path = path if Path(path).is_absolute() else FileUtil.url_to_absolute(path)
    image_path = Path(absolute_path).resolve()
    allowed_dir = FileUtil.IMAGES_DIR.resolve()

    if not image_path.is_relative_to(allowed_dir) or not image_path.exists():
        raise FileNotFoundError

    with image_path.open("rb") as f:
        return f.read()


async def _get_image_bytes(path_or_url: str) -> bytes:
    parsed_url = urlparse(path_or_url)
    if parsed_url.scheme in ("http", "https"):
        return await _fetch_image_from_url(path_or_url)

    return await _read_image_from_path(path_or_url)


async def get_image_base64(path_or_url: str) -> str:
    """Return image as a base64-encoded data URL."""
    image_bytes = await _get_image_bytes(path_or_url)
    base64_data = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:image/png;base64,{base64_data}"


async def get_image_as_numpy(path_or_url: str) -> NDArray[Any]:
    """Return image as a numpy array (BGR, OpenCV default)."""
    image_bytes = await _get_image_bytes(path_or_url)
    nparr = np.frombuffer(image_bytes, np.uint8)

    result: NDArray[Any] | None = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if result is None:
        error_msg = f"Failed to decode image from {path_or_url}"
        raise ValueError(error_msg)

    return result
