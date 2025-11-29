import base64
import io
import re
import uuid
from uuid import UUID

from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from repositories.image_repository import ImageRepository
from services.base_service import BaseService
from services.file_service import FileService


class ImageUriParser(BaseService):
    # 設定合理的圖片像素限制 (200 million pixels ≈ 14k x 14k)
    MAX_IMAGE_PIXELS = 200 * 1024 * 1024
    # 最大圖片尺寸限制 (寬度或高度)
    MAX_DIMENSION = 8192

    def __init__(self, file_service: FileService):
        super().__init__()
        self.file_service = file_service
        self.base64_image_pattern = re.compile(
            r"!\[([^\]]*)\]\(data:image/([^;]+);base64,([A-Za-z0-9+/=]+)\)",
            re.MULTILINE,
        )
        # 設定 PIL 的最大像素限制
        Image.MAX_IMAGE_PIXELS = self.MAX_IMAGE_PIXELS

    async def convert(
        self,
        markdown_content: str,
        thesis_id: UUID,
        db_session: AsyncSession,
    ) -> str:
        matches = list(self.base64_image_pattern.finditer(markdown_content))

        if not matches:
            return markdown_content

        self.logger.info(f"Found {len(matches)} base64 images, starting to process")

        processed_content = markdown_content
        image_repo = ImageRepository(db_session)

        # 從後往前替換，避免位置偏移問題
        for idx, match in enumerate(reversed(matches)):
            image_index = len(matches) - idx
            processed_content = await self._replace_image_uri(
                match,
                processed_content,
                thesis_id,
                image_repo,
                image_index,
            )

        self.logger.info(f"Image processing completed, processed {len(matches)} images")

        return processed_content

    async def _replace_image_uri(
        self,
        match: re.Match[str],
        processed_content: str,
        thesis_id: UUID,
        image_repo: ImageRepository,
        image_index: int,
    ) -> str:
        try:
            alt_text = match.group(1) or f"圖{image_index}"
            base64_data = match.group(3)

            self.logger.debug(f"Starting to process image: {alt_text}")
            image_data = self._get_image_from_base64(base64_data)

            image_url = await self._save_image(
                image=image_data,
                alt_text=alt_text,
                thesis_id=thesis_id,
                image_repo=image_repo,
            )

            new_image_tag = f"![{alt_text}]({image_url})"
            self.logger.debug(
                f"Image processed successfully: {alt_text} -> {image_url}",
            )

            return (
                processed_content[: match.start()]
                + new_image_tag
                + processed_content[match.end() :]
            )
        except ValueError as e:
            # 圖片處理相關的錯誤
            self.logger.exception(f"Image processing failed ({alt_text}): {e!s}")
            # 保留原始的 base64 圖片，但添加錯誤標記
            return processed_content
        except Exception as e:
            # 其他未預期的錯誤
            self.logger.exception(
                f"Unexpected error occurred while processing image ({alt_text}): {e!s}",
            )
            return processed_content

    async def _save_image(
        self,
        image: bytes,
        alt_text: str,
        thesis_id: UUID,
        image_repo: ImageRepository,
    ) -> str:
        file_path = await self.file_service.save_image(
            file=image,
            filename=f"extracted_image_{uuid.uuid4().hex[:8]}.jpg",
            skip_size_check=True,
        )

        await image_repo.create(alt=alt_text, path=file_path, thesis_id=thesis_id)

        return self.file_service.path_to_url(file_path)

    def _get_image_from_base64(self, base64_data: str) -> bytes:
        try:
            image_data = base64.b64decode(base64_data)
            return self._normalize_image(image_data)
        except Exception as e:
            self.logger.exception(f"Base64 image decoding failed: {e!s}")
            msg = f"Unable to decode base64 image data: {e!s}"
            raise ValueError(msg)

    def _normalize_image(self, image_data: bytes) -> bytes:
        try:
            # 安全地開啟圖片，不會觸發解壓縮炸彈警告
            image = Image.open(io.BytesIO(image_data))

            # 檢查圖片尺寸並進行必要的調整
            image = self._resize_if_too_large(image)

            # 轉換為 JPG 格式
            if image.mode in ("RGBA", "LA", "P"):
                # 處理透明背景，轉為白色背景
                background = Image.new("RGB", image.size, (255, 255, 255))
                if image.mode == "P":
                    image = image.convert("RGBA")
                background.paste(
                    image,
                    mask=image.split()[-1] if image.mode in ("RGBA", "LA") else None,
                )
                image = background
            elif image.mode not in ("RGB", "L"):
                # 確保圖片格式相容
                image = image.convert("RGB")

            # 儲存為 JPG
            output_buffer = io.BytesIO()
            image.save(output_buffer, format="JPEG", quality=95, optimize=True)

            return output_buffer.getvalue()

        except Exception as e:
            self.logger.exception(f"Image normalization failed: {e!s}")
            msg = f"Unable to process image: {e!s}"
            raise ValueError(msg)

    def _resize_if_too_large(self, image: Image.Image) -> Image.Image:
        width, height = image.size
        total_pixels = width * height

        # 記錄原始圖片資訊
        self.logger.info(
            f"Processing image: {width}x{height} ({total_pixels:,} pixels)",
        )

        # 如果圖片像素數超過限制，進行縮放
        if total_pixels > self.MAX_IMAGE_PIXELS:
            # 計算縮放比例
            scale_factor = (self.MAX_IMAGE_PIXELS / total_pixels) ** 0.5
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)

            self.logger.warning(
                f"Image pixels ({total_pixels:,}) exceed limit ({self.MAX_IMAGE_PIXELS:,}), "
                f"resizing to {new_width}x{new_height}",
            )

            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # 如果單一維度過大，也進行調整
        elif width > self.MAX_DIMENSION or height > self.MAX_DIMENSION:
            if width > height:
                new_width = self.MAX_DIMENSION
                new_height = int(height * self.MAX_DIMENSION / width)
            else:
                new_height = self.MAX_DIMENSION
                new_width = int(width * self.MAX_DIMENSION / height)

            self.logger.warning(
                f"Image dimensions ({width}x{height}) exceed single dimension limit ({self.MAX_DIMENSION}), "
                f"resizing to {new_width}x{new_height}",
            )

            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        return image
