"""Unit tests for ImageRepository."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from models import Thesis
from repositories.image_repository import ImageRepository
from schemas.image import ImageCreateData, ImageUpdateData

# Constants for test assertions
EXPECTED_IMAGES_TWO = 2
EXPECTED_IMAGES_THREE = 3
LONG_PATH_LENGTH = 1000


@pytest.mark.asyncio
class TestImageRepository:
    """Test suite for ImageRepository."""

    async def test_create_image(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating a new image."""
        repo = ImageRepository(test_session)
        alt_text = "Test Image"
        image_path = "/path/to/image.png"

        image = await repo.create(
            data=ImageCreateData(
                alt=alt_text,
                path=image_path,
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        assert image is not None
        assert image.id is not None
        assert image.alt == alt_text
        assert image.path == image_path
        assert image.thesis_id == test_thesis.id
        assert image.created_at is not None

    async def test_get_by_id_existing(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving an existing image by ID."""
        repo = ImageRepository(test_session)

        created_image = await repo.create(
            data=ImageCreateData(
                alt="Test Image",
                path="/path/to/image.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        retrieved_image = await repo.get_by_id(created_image.id)

        assert retrieved_image is not None
        assert retrieved_image.id == created_image.id
        assert retrieved_image.alt == created_image.alt
        assert retrieved_image.path == created_image.path

    async def test_get_by_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving a non-existing image by ID."""
        repo = ImageRepository(test_session)
        non_existing_id = uuid4()

        image = await repo.get_by_id(non_existing_id)

        assert image is None

    async def test_get_by_thesis_id(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving all images for a thesis."""
        repo = ImageRepository(test_session)

        image1 = await repo.create(
            data=ImageCreateData(
                alt="Image 1",
                path="/path/to/image1.png",
                thesis_id=test_thesis.id,
            ),
        )
        image2 = await repo.create(
            data=ImageCreateData(
                alt="Image 2",
                path="/path/to/image2.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        images = await repo.get_by_thesis_id(test_thesis.id)

        assert len(images) == EXPECTED_IMAGES_TWO
        image_ids = {img.id for img in images}
        assert image1.id in image_ids
        assert image2.id in image_ids

    async def test_get_by_thesis_id_empty(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving images for a thesis with no images."""
        repo = ImageRepository(test_session)

        images = await repo.get_by_thesis_id(test_thesis.id)

        assert len(images) == 0
        assert images == []

    async def test_get_by_thesis_id_ordered_by_created_at(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test that images are ordered by created_at ascending."""
        repo = ImageRepository(test_session)

        # Mock datetime to ensure distinct timestamps
        base_time = datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC)

        with patch("models.image.datetime") as mock_datetime:
            # First image - 12:00:00
            mock_datetime.now.return_value = base_time
            img1 = await repo.create(
                data=ImageCreateData(
                    alt="First",
                    path="/path/1.png",
                    thesis_id=test_thesis.id,
                ),
            )
            await test_session.flush()

            # Second image - 12:00:01
            mock_datetime.now.return_value = base_time + timedelta(seconds=1)
            img2 = await repo.create(
                data=ImageCreateData(
                    alt="Second",
                    path="/path/2.png",
                    thesis_id=test_thesis.id,
                ),
            )
            await test_session.flush()

            # Third image - 12:00:02
            mock_datetime.now.return_value = base_time + timedelta(seconds=2)
            img3 = await repo.create(
                data=ImageCreateData(
                    alt="Third",
                    path="/path/3.png",
                    thesis_id=test_thesis.id,
                ),
            )
            await test_session.commit()

        images = await repo.get_by_thesis_id(test_thesis.id)

        assert len(images) == EXPECTED_IMAGES_THREE
        assert images[0].id == img1.id
        assert images[1].id == img2.id
        assert images[2].id == img3.id

    async def test_get_by_id_and_thesis(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving an image by ID and thesis ID."""
        repo = ImageRepository(test_session)

        created_image = await repo.create(
            data=ImageCreateData(
                alt="Test Image",
                path="/path/to/image.png",
                thesis_id=test_thesis.id,
            ),
        )

        retrieved_image = await repo.get_by_id_and_thesis(
            created_image.id,
            test_thesis.id,
        )

        assert retrieved_image is not None
        assert retrieved_image.id == created_image.id
        assert retrieved_image.thesis_id == test_thesis.id

    async def test_get_by_id_and_thesis_wrong_thesis(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test retrieving an image with wrong thesis ID."""
        repo = ImageRepository(test_session)

        created_image = await repo.create(
            data=ImageCreateData(
                alt="Test Image",
                path="/path/to/image.png",
                thesis_id=test_thesis.id,
            ),
        )

        wrong_thesis_id = uuid4()
        retrieved_image = await repo.get_by_id_and_thesis(
            created_image.id,
            wrong_thesis_id,
        )

        assert retrieved_image is None

    async def test_update_image_alt(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test updating an image's alt text."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="Original Alt",
                path="/path/to/image.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        new_alt = "Updated Alt Text"
        updated_image = await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt=new_alt,
            ),
        )
        await test_session.commit()

        assert updated_image is not None
        assert updated_image.alt == new_alt
        assert updated_image.path == image.path

    async def test_update_image_path_immutable(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test that image path is immutable and cannot be updated."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="Test Image",
                path="/original/path.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        original_path = image.path
        updated_image = await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt="Updated Alt",
            ),
        )
        await test_session.commit()

        assert updated_image is not None
        assert updated_image.path == original_path
        assert updated_image.alt == "Updated Alt"

    async def test_update_image_alt_only(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test updating only the alt field of an image."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="Original",
                path="/original.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        updated_image = await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt="Updated Alt",
            ),
        )
        await test_session.commit()

        assert updated_image is not None
        assert updated_image.alt == "Updated Alt"
        assert updated_image.path == "/original.png"

    async def test_update_non_existing_image(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test updating a non-existing image."""
        repo = ImageRepository(test_session)
        non_existing_id = uuid4()

        updated_image = await repo.update(
            data=ImageUpdateData(
                image_id=non_existing_id,
                alt="New Alt",
            ),
        )
        await test_session.commit()

        assert updated_image is None

    async def test_update_preserves_original_path(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test that updating preserves the original path."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="Test",
                path="/test.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        original_path = image.path
        updated_image = await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt="Updated Test",
            ),
        )
        await test_session.commit()

        assert updated_image is not None
        assert updated_image.alt == "Updated Test"
        assert updated_image.path == original_path

    async def test_delete_existing_image(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test deleting an existing image."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="To Delete",
                path="/delete.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        result = await repo.delete(image.id)
        await test_session.commit()

        assert result is True

        deleted_image = await repo.get_by_id(image.id)
        assert deleted_image is None

    async def test_delete_non_existing_image(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test deleting a non-existing image."""
        repo = ImageRepository(test_session)
        non_existing_id = uuid4()

        result = await repo.delete(non_existing_id)
        await test_session.commit()

        assert result is False

    # ==================== Edge Case Tests ====================

    async def test_create_image_with_empty_alt(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating image with empty alt text."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="",
                path="/test.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        assert image.alt == ""

    async def test_create_image_with_very_long_path(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating image with very long path."""
        repo = ImageRepository(test_session)
        long_path = "/" + "a" * LONG_PATH_LENGTH + ".png"

        image = await repo.create(
            data=ImageCreateData(
                alt="Test",
                path=long_path,
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        assert image.path == long_path
        assert len(image.path) > LONG_PATH_LENGTH

    async def test_create_image_with_special_characters(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test creating image with special characters in alt text."""
        repo = ImageRepository(test_session)
        special_alt = "測試圖片 <test> & 'quotes' \"emoji\" 🖼️"

        image = await repo.create(
            data=ImageCreateData(
                alt=special_alt,
                path="/test.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        assert image.alt == special_alt

    async def test_update_to_empty_alt(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test updating image alt to empty value."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="Original",
                path="/original.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.commit()

        updated = await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt="",
            ),
        )
        await test_session.commit()

        assert updated is not None
        assert updated.alt == ""
        assert updated.path == "/original.png"

    # (Removed bulk-create image stress test)

    async def test_transaction_consistency(
        self,
        test_session: AsyncSession,
        test_thesis: Thesis,
    ) -> None:
        """Test that multiple operations in transaction are consistent."""
        repo = ImageRepository(test_session)

        image = await repo.create(
            data=ImageCreateData(
                alt="Original",
                path="/original.png",
                thesis_id=test_thesis.id,
            ),
        )
        await test_session.flush()

        await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt="Updated Alt",
            ),
        )
        await test_session.flush()

        await repo.update(
            data=ImageUpdateData(
                image_id=image.id,
                alt="Final Alt",
            ),
        )
        await test_session.commit()

        retrieved = await repo.get_by_id(image.id)
        assert retrieved is not None
        assert retrieved.alt == "Final Alt"
        assert retrieved.path == "/original.png"
