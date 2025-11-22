from typing import TypedDict

import cv2
import numpy as np
from cpbd import compute as cpbd_compute
from pypiqe import piqe


class QualityResult(TypedDict):
    """Image quality evaluation result."""

    piqe_score: float
    brisque_score: float
    cpbd_score: float
    clarity_level: str
    interpretation: str


class ImageQualityAssessor:
    """Assess image quality using multiple metrics (BRISQUE, PIQE, CPBD)."""

    # Image dimension constants
    _COLOR_CHANNELS = 3

    # Quality thresholds
    _PIQE_CLEAR_THRESHOLD = 20
    _PIQE_MEDIUM_THRESHOLD = 35
    _BRISQUE_CLEAR_THRESHOLD = 30
    _BRISQUE_MEDIUM_THRESHOLD = 60
    _CPBD_CLEAR_THRESHOLD = 0.6
    _CPBD_MEDIUM_THRESHOLD = 0.4

    # Normalization constant
    _CPBD_NORMALIZATION_FACTOR = 100

    def __init__(self) -> None:
        self.__brisque = cv2.quality.QualityBRISQUE_create(
            "/app/agents/image_reader/brisque_model_live.yml",
            "/app/agents/image_reader/brisque_range_live.yml",
        )

    def __is_color_image(self, img: np.ndarray) -> bool:
        """Check if image is color (3 channels) or grayscale."""
        return len(img.shape) == self._COLOR_CHANNELS

    def score_brisque(self, img: np.ndarray) -> float:
        """Calculate BRISQUE score (lower is better)."""
        img_gray = (
            cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if self.__is_color_image(img) else img
        )
        return float(self.__brisque.compute(img_gray)[0])

    def score_piqe(self, img: np.ndarray) -> float:
        """Calculate PIQE score (lower is better)."""
        img_rgb = (
            cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if self.__is_color_image(img) else img
        )
        return float(piqe(img_rgb)[0])

    def score_cpbd(self, img: np.ndarray) -> float:
        """Calculate CPBD score (higher is better)."""
        img_gray = (
            cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if self.__is_color_image(img) else img
        )
        return float(cpbd_compute(img_gray))

    def evaluate(self, img: np.ndarray) -> QualityResult:
        """Evaluate image quality and return comprehensive assessment.

        Args:
            img: Input image as numpy array (BGR or grayscale)

        Returns:
            Dictionary containing quality scores and interpretation
        """
        brisque_score = self.score_brisque(img)
        piqe_score = self.score_piqe(img)
        cpbd_score = self.score_cpbd(img)

        # Normalize CPBD to 0-100 scale (invert: higher original = lower normalized)
        cpbd_norm = (1 - cpbd_score) * self._CPBD_NORMALIZATION_FACTOR

        clarity, desc = self.__classify_clarity(piqe_score, brisque_score, cpbd_score)

        return {
            "piqe_score": round(piqe_score, 2),
            "brisque_score": round(brisque_score, 2),
            "cpbd_score": round(cpbd_norm, 2),
            "clarity_level": clarity,
            "interpretation": desc,
        }

    def __classify_clarity(
        self,
        piqe_score: float,
        brisque_score: float,
        cpbd_score: float,
    ) -> tuple[str, str]:
        """Classify image clarity based on quality scores.

        Args:
            piqe_score: PIQE quality score
            brisque_score: BRISQUE quality score
            cpbd_score: CPBD sharpness score

        Returns:
            Tuple of (clarity_level, description)
        """
        if (
            piqe_score <= self._PIQE_CLEAR_THRESHOLD
            and brisque_score <= self._BRISQUE_CLEAR_THRESHOLD
            and cpbd_score >= self._CPBD_CLEAR_THRESHOLD
        ):
            return (
                "Clear",
                "畫面非常清晰, 印刷後可完整呈現細節。",
            )

        if (
            piqe_score <= self._PIQE_MEDIUM_THRESHOLD
            or brisque_score <= self._BRISQUE_MEDIUM_THRESHOLD
            or self._CPBD_MEDIUM_THRESHOLD <= cpbd_score < self._CPBD_CLEAR_THRESHOLD
        ):
            return (
                "Medium",
                "畫質中等, 細節尚可; 印刷後可能略微失焦但仍可辨識。",
            )

        return (
            "Blurry",
            "圖片模糊或結構破壞明顯, 印刷後清晰度不足。",
        )
