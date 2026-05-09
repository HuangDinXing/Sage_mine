from pathlib import Path
from typing import Any, TypedDict

import cv2
from cpbd import compute as cpbd_compute
from langchain.tools import tool
from numpy.typing import NDArray
from pydantic import BaseModel, Field
from pypiqe import piqe

from .helpers import get_image_as_numpy

ASSESS_IMAGE_QUALITY_DESC = """\
Scores an image's clarity and classifies it as Clear, Medium, or Blurry. Use for sharpness questions; content questions go to `check_image`.

Prefer `clarity_level` for compliance decisions: Clear = compliant, Medium = marginal (mention but do not fail), Blurry = violation. The raw PIQE / BRISQUE / CPBD scores are for justifying a marginal verdict only.\
"""


class AssessImageQualityArgs(BaseModel):
    image_url: str = Field(..., description="Path or URL of the image to assess")


class QualityResult(TypedDict):
    """Image quality evaluation result."""

    piqe_score: float
    brisque_score: float
    cpbd_score: float
    clarity_level: str
    interpretation: str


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


def _is_color_image(img: NDArray[Any]) -> bool:
    return img.ndim == _COLOR_IMAGE_NDIM


def _to_grayscale(img: NDArray[Any]) -> NDArray[Any]:
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if _is_color_image(img) else img


def _to_rgb(img: NDArray[Any]) -> NDArray[Any]:
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if _is_color_image(img) else img


def score_brisque(img_gray: NDArray[Any]) -> float:
    """Calculate BRISQUE score (lower is better)."""

    return float(_brisque.compute(img_gray)[0])


def score_piqe(img_rgb: NDArray[Any]) -> float:
    """Calculate PIQE score (lower is better)."""
    return float(piqe(img_rgb)[0])


def score_cpbd(img_gray: NDArray[Any]) -> float:
    """Calculate CPBD score (higher is better)."""
    return float(cpbd_compute(img_gray))


def evaluate(img: NDArray[Any]) -> QualityResult:
    """Evaluate image quality and return comprehensive assessment."""
    img_gray = _to_grayscale(img)
    img_rgb = _to_rgb(img)

    brisque_score = score_brisque(img_gray)
    piqe_score = score_piqe(img_rgb)
    cpbd_score = score_cpbd(img_gray)

    # Invert CPBD: higher original score = better, but we want lower = better
    cpbd_norm = (1 - cpbd_score) * _CPBD_NORMALIZATION_FACTOR

    clarity, desc = _classify_clarity(piqe_score, brisque_score, cpbd_score)

    return {
        "piqe_score": round(piqe_score, 2),
        "brisque_score": round(brisque_score, 2),
        "cpbd_score": round(cpbd_norm, 2),
        "clarity_level": clarity,
        "interpretation": desc,
    }


def _classify_clarity(
    piqe_score: float,
    brisque_score: float,
    cpbd_score: float,
) -> tuple[str, str]:
    """Classify image clarity based on quality scores."""
    if (
        piqe_score <= _PIQE_CLEAR_THRESHOLD
        and brisque_score <= _BRISQUE_CLEAR_THRESHOLD
        and cpbd_score >= _CPBD_CLEAR_THRESHOLD
    ):
        return (
            "Clear",
            "畫面非常清晰, 印刷後可完整呈現細節。",
        )

    if (
        piqe_score <= _PIQE_MEDIUM_THRESHOLD
        or brisque_score <= _BRISQUE_MEDIUM_THRESHOLD
        or _CPBD_MEDIUM_THRESHOLD <= cpbd_score < _CPBD_CLEAR_THRESHOLD
    ):
        return (
            "Medium",
            "畫質中等, 細節尚可; 印刷後可能略微失焦但仍可辨識。",
        )

    return (
        "Blurry",
        "圖片模糊或結構破壞明顯, 印刷後清晰度不足。",
    )


@tool(description=ASSESS_IMAGE_QUALITY_DESC, args_schema=AssessImageQualityArgs)
async def assess_image_quality(image_url: str) -> QualityResult | str:
    try:
        img = await get_image_as_numpy(image_url)
    except FileNotFoundError:
        return f"Error: image not found at '{image_url}'."
    except PermissionError:
        return f"Error: no permission to read image at '{image_url}'."
    except Exception as e:
        return f"Error: failed to load image '{image_url}': {e!s}"

    try:
        return evaluate(img)
    except Exception as e:
        return f"Error: failed to assess image quality: {e!s}"
