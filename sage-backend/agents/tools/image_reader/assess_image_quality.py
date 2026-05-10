from pathlib import Path
from typing import Any, TypedDict

import cv2
from cpbd import compute as cpbd_compute
from langchain.tools import tool
from numpy.typing import NDArray
from pydantic import BaseModel, Field
from pypiqe import piqe

from ._loader import get_image_as_numpy

ASSESS_IMAGE_QUALITY_DESC = """\
Scores an image's clarity and classifies it as Clear, Medium, or Blurry. Use for sharpness questions; content questions go to `check_image`.

Prefer `clarity_level` for compliance decisions: Clear = compliant, Medium = marginal (mention but do not fail), Blurry = violation. The raw PIQE / BRISQUE / CPBD scores are for justifying a marginal verdict only.\
"""

_IMAGE_LOAD_FAILED_TMPL = "Error: failed to load image '{image_url}': {error}"
_ASSESS_FAILED_TMPL = "Error: failed to assess image quality: {error}"

_DESC_CLEAR = "畫面非常清晰, 印刷後可完整呈現細節。"
_DESC_MEDIUM = "畫質中等, 細節尚可; 印刷後可能略微失焦但仍可辨識。"
_DESC_BLURRY = "圖片模糊或結構破壞明顯, 印刷後清晰度不足。"

_LEVEL_CLEAR = "Clear"
_LEVEL_MEDIUM = "Medium"
_LEVEL_BLURRY = "Blurry"

_COLOR_IMAGE_NDIM = 3

_PIQE_CLEAR_THRESHOLD = 20
_PIQE_MEDIUM_THRESHOLD = 35
_BRISQUE_CLEAR_THRESHOLD = 30
_BRISQUE_MEDIUM_THRESHOLD = 60
_CPBD_CLEAR_THRESHOLD = 0.6
_CPBD_MEDIUM_THRESHOLD = 0.4
_CPBD_NORMALIZATION_FACTOR = 100

_MODEL_DIR = Path(__file__).parent
_BRISQUE_MODEL_PATH = _MODEL_DIR / "brisque_model_live.yml"
_BRISQUE_RANGE_PATH = _MODEL_DIR / "brisque_range_live.yml"

_brisque = cv2.quality.QualityBRISQUE_create(  # type: ignore[attr-defined]
    str(_BRISQUE_MODEL_PATH),
    str(_BRISQUE_RANGE_PATH),
)


class AssessImageQualityArgs(BaseModel):
    image_url: str = Field(..., description="Path or URL of the image to assess")


class QualityResult(TypedDict):
    piqe_score: float
    brisque_score: float
    cpbd_score: float
    clarity_level: str
    interpretation: str


def _is_color_image(img: NDArray[Any]) -> bool:
    return img.ndim == _COLOR_IMAGE_NDIM


def _to_grayscale(img: NDArray[Any]) -> NDArray[Any]:
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if _is_color_image(img) else img


def _to_rgb(img: NDArray[Any]) -> NDArray[Any]:
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if _is_color_image(img) else img


def _score_brisque(img_gray: NDArray[Any]) -> float:
    return float(_brisque.compute(img_gray)[0])


def _score_piqe(img_rgb: NDArray[Any]) -> float:
    return float(piqe(img_rgb)[0])


def _score_cpbd(img_gray: NDArray[Any]) -> float:
    return float(cpbd_compute(img_gray))


def _classify_clarity(
    piqe_score: float,
    brisque_score: float,
    cpbd_score: float,
) -> tuple[str, str]:
    if (
        piqe_score <= _PIQE_CLEAR_THRESHOLD
        and brisque_score <= _BRISQUE_CLEAR_THRESHOLD
        and cpbd_score >= _CPBD_CLEAR_THRESHOLD
    ):
        return _LEVEL_CLEAR, _DESC_CLEAR

    if (
        piqe_score <= _PIQE_MEDIUM_THRESHOLD
        or brisque_score <= _BRISQUE_MEDIUM_THRESHOLD
        or _CPBD_MEDIUM_THRESHOLD <= cpbd_score < _CPBD_CLEAR_THRESHOLD
    ):
        return _LEVEL_MEDIUM, _DESC_MEDIUM

    return _LEVEL_BLURRY, _DESC_BLURRY


def _assess_image_quality_impl(img: NDArray[Any]) -> QualityResult:
    img_gray = _to_grayscale(img)
    img_rgb = _to_rgb(img)

    brisque_score = _score_brisque(img_gray)
    piqe_score = _score_piqe(img_rgb)
    cpbd_score = _score_cpbd(img_gray)

    cpbd_norm = (1 - cpbd_score) * _CPBD_NORMALIZATION_FACTOR

    clarity, desc = _classify_clarity(piqe_score, brisque_score, cpbd_score)

    return {
        "piqe_score": round(piqe_score, 2),
        "brisque_score": round(brisque_score, 2),
        "cpbd_score": round(cpbd_norm, 2),
        "clarity_level": clarity,
        "interpretation": desc,
    }


@tool(description=ASSESS_IMAGE_QUALITY_DESC, args_schema=AssessImageQualityArgs)
async def assess_image_quality(image_url: str) -> QualityResult | str:
    try:
        img = await get_image_as_numpy(image_url)
    except Exception as e:
        return _IMAGE_LOAD_FAILED_TMPL.format(image_url=image_url, error=e)

    try:
        return _assess_image_quality_impl(img)
    except Exception as e:
        return _ASSESS_FAILED_TMPL.format(error=e)
