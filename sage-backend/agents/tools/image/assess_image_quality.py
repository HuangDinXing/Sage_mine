from typing import Any

import cv2
from cpbd import compute as cpbd_compute
from langchain.tools import tool
from numpy.typing import NDArray
from pydantic import BaseModel, Field

from ._loader import get_image_as_numpy

ASSESS_IMAGE_QUALITY_DESC = """\
Assesses an image's sharpness.
"""

_IMAGE_LOAD_FAILED_TMPL = "Error: failed to load image '{image_url}': {error}"
_ASSESS_FAILED_TMPL = "Error: failed to assess image quality: {error}"

_DESC_CLEAR_TMPL = "圖片清晰 (CPBD: {score:.2f})"
_DESC_BLURRY_TMPL = "圖片模糊 (CPBD: {score:.2f})"

_COLOR_IMAGE_NDIM = 3
_CPBD_CLEAR_THRESHOLD = 0.6


class AssessImageQualityArgs(BaseModel):
    image_url: str = Field(..., description="Path or URL of the image to assess")


def _to_grayscale(img: NDArray[Any]) -> NDArray[Any]:
    if img.ndim == _COLOR_IMAGE_NDIM:
        return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return img


def _score_cpbd(img_gray: NDArray[Any]) -> float:
    return float(cpbd_compute(img_gray))


def _describe(cpbd_score: float) -> str:
    template = (
        _DESC_CLEAR_TMPL if cpbd_score >= _CPBD_CLEAR_THRESHOLD else _DESC_BLURRY_TMPL
    )
    return template.format(score=cpbd_score)


def _assess_image_quality_impl(img: NDArray[Any]) -> str:
    img_gray = _to_grayscale(img)
    cpbd_score = _score_cpbd(img_gray)
    return _describe(cpbd_score)


@tool(description=ASSESS_IMAGE_QUALITY_DESC, args_schema=AssessImageQualityArgs)
async def assess_image_quality(image_url: str) -> str:
    try:
        img = await get_image_as_numpy(image_url)
    except Exception as e:
        return _IMAGE_LOAD_FAILED_TMPL.format(image_url=image_url, error=e)

    try:
        return _assess_image_quality_impl(img)
    except Exception as e:
        return _ASSESS_FAILED_TMPL.format(error=e)
