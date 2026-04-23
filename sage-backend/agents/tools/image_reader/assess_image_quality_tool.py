from pathlib import Path
from typing import Any, TypedDict

import cv2
from cpbd import compute as cpbd_compute
from langchain.tools import tool
from numpy.typing import NDArray
from pypiqe import piqe

from .helpers import get_image_as_numpy

ASSESS_IMAGE_QUALITY_DESC = """\
Assess image clarity and print quality using computer vision metrics.

Use this tool when:
- Checking if images are clear enough for thesis printing
- Verifying image quality meets publication standards
- Detecting blurry or low-quality figures

Returns a dict with {piqe_score, brisque_score, cpbd_score, clarity_level, interpretation} where:
- `piqe_score`: PIQE quality score (0-100, lower is better)
- `brisque_score`: BRISQUE quality score (0-100, lower is better)
- `cpbd_score`: CPBD sharpness score normalized (0-100, lower is better)
- `clarity_level`: Classification as "Clear", "Medium", or "Blurry"
- `interpretation`: Human-readable description of print quality impact

Example output:
  {piqe_score: 15.2, brisque_score: 22.5, cpbd_score: 35.0, clarity_level: "Clear", interpretation: "..."}

Limitations:
- Only assesses technical quality (blur, noise), not content correctness
- For visual content analysis, use `get_image_tool` + vision model instead"""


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


@tool(description=ASSESS_IMAGE_QUALITY_DESC)
async def assess_image_quality_tool(image_url: str) -> QualityResult | str:
    try:
        # Attempt to load the image
        try:
            img = await get_image_as_numpy(image_url)
        except FileNotFoundError:
            return f"ERROR [Image Loading Failed]: The image file was not found at '{image_url}'. Please verify the image path is correct and the file exists."
        except PermissionError:
            return f"ERROR [Image Loading Failed]: No permission to access the image at '{image_url}'. Please check file permissions."
        except Exception as e:
            return f"ERROR [Image Loading Failed]: Could not load image from '{image_url}'. Technical details: {type(e).__name__}: {e!s}"

        # Attempt to evaluate image quality
        try:
            return evaluate(img)
        except Exception as e:
            return f"ERROR [Quality Assessment Failed]: Failed to compute image quality metrics. This could be due to unsupported image format, corrupted image data, or metric calculation errors. Technical details: {type(e).__name__}: {e!s}"

    except Exception as e:
        return f"ERROR [Unexpected Tool Error]: An unexpected error occurred in the image quality assessment process. Technical details: {type(e).__name__}: {e!s}"
