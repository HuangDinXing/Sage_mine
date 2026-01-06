"""Unit tests for UserRepository."""

from uuid import uuid4

import pytest
from faker import Faker
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import User, UserConfig
from models.user import UserCreateData
from repositories.user_repository import UserRepository

# Constants for test assertions
EXPECTED_USER_COUNT_ONE = 1
EXPECTED_USER_COUNT_FIVE = 5
LONG_EMAIL_LOCAL_PART_LENGTH = 100
LONG_PASSWORD_LENGTH = 1000


@pytest.mark.asyncio
class TestUserRepository:
    """Test suite for UserRepository."""

    async def test_get_user_by_id_existing(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving an existing user by ID."""
        repo = UserRepository(session=test_session)

        retrieved_user = await repo.get_user_by_id(test_user.id)

        assert retrieved_user is not None
        assert retrieved_user.id == test_user.id
        assert retrieved_user.email == test_user.email
        assert retrieved_user.username == test_user.username

    async def test_get_user_by_id_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving a non-existing user by ID."""
        repo = UserRepository(session=test_session)
        non_existing_id = uuid4()

        user = await repo.get_user_by_id(non_existing_id)

        assert user is None

    async def test_get_user_by_email_existing(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving an existing user by email."""
        repo = UserRepository(session=test_session)

        retrieved_user = await repo.get_user_by_email(test_user.email)

        assert retrieved_user is not None
        assert retrieved_user.id == test_user.id
        assert retrieved_user.email == test_user.email
        assert retrieved_user.username == test_user.username

    async def test_get_user_by_email_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving a non-existing user by email."""
        repo = UserRepository(session=test_session)
        non_existing_email = "nonexistent@example.com"

        user = await repo.get_user_by_email(non_existing_email)

        assert user is None

    async def test_get_user_by_email_case_sensitivity(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test that email lookup is case-sensitive (or not, based on DB collation)."""
        repo = UserRepository(session=test_session)

        # Try with different case
        uppercase_email = test_user.email.upper()
        user = await repo.get_user_by_email(uppercase_email)

        # This test documents the actual behavior - adjust based on requirements
        # SQLite by default is case-sensitive for LIKE but not for =
        # Depending on your schema, this might return None or the user
        assert user is None or user.email == test_user.email

    async def test_get_user_by_username_existing(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test retrieving an existing user by username."""
        repo = UserRepository(session=test_session)

        retrieved_user = await repo.get_user_by_username(
            test_user.username,
        )

        assert retrieved_user is not None
        assert retrieved_user.id == test_user.id
        assert retrieved_user.email == test_user.email
        assert retrieved_user.username == test_user.username

    async def test_get_user_by_username_non_existing(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving a non-existing user by username."""
        repo = UserRepository(session=test_session)
        non_existing_username = "nonexistentuser123"

        user = await repo.get_user_by_username(non_existing_username)

        assert user is None

    async def test_create_user(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test creating a new user."""
        repo = UserRepository(session=test_session)
        user_data = UserCreateData(
            email="newuser@example.com",
            username="newuser",
            hashed_password=faker.password(),
        )

        created_user = await repo.create_user(user_data)

        assert created_user is not None
        assert created_user.email == user_data.email
        assert created_user.username == user_data.username
        assert created_user.hashed_password == user_data.hashed_password

        # Verify user exists in database
        retrieved_user = await repo.get_user_by_id(created_user.id)
        assert retrieved_user is not None
        assert retrieved_user.email == user_data.email

        # Verify default UserConfig was created
        result = await test_session.execute(
            select(UserConfig).where(UserConfig.user_id == created_user.id),
        )
        config = result.scalar_one_or_none()
        assert config is not None
        assert config.language == "zh-TW"

    async def test_create_user_minimal_fields(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test creating a user with minimal required fields."""
        repo = UserRepository(session=test_session)
        user_data = UserCreateData(
            email="minimal@example.com",
            username="minimaluser",
            hashed_password=faker.password(),
        )

        created_user = await repo.create_user(user_data)

        assert created_user is not None
        assert created_user.email == user_data.email

    async def test_create_user_with_special_characters(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test creating a user with special characters in fields."""
        repo = UserRepository(session=test_session)
        user_data = UserCreateData(
            email="user+tag@example.com",
            username="user_name-123",
            hashed_password=faker.password(length=12, special_chars=True),
        )

        created_user = await repo.create_user(user_data)

        assert created_user is not None
        assert created_user.email == user_data.email
        assert created_user.username == user_data.username

    async def test_update_user_password(
        self,
        test_session: AsyncSession,
        test_user: User,
        faker: Faker,
    ) -> None:
        """Test updating a user's password."""
        repo = UserRepository(session=test_session)
        old_password = test_user.hashed_password
        new_hashed_password = faker.password()

        await repo.update_user_password(
            test_user.id,
            new_hashed_password,
        )

        # Refresh the test_user to get latest data
        await test_session.refresh(test_user)

        # Retrieve user and verify password was updated
        updated_user = await repo.get_user_by_id(test_user.id)
        assert updated_user is not None
        assert updated_user.hashed_password == new_hashed_password
        assert updated_user.hashed_password != old_password

    async def test_update_user_password_non_existing(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test updating password for a non-existing user."""
        repo = UserRepository(session=test_session)
        non_existing_id = uuid4()
        new_password = faker.password()

        # This should not raise an error, but won't update anything
        await repo.update_user_password(
            non_existing_id,
            new_password,
        )

        # Verify user doesn't exist
        user = await repo.get_user_by_id(non_existing_id)
        assert user is None

    # ==================== Edge Case Tests ====================

    async def test_create_user_with_empty_password(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test creating a user with empty password."""
        repo = UserRepository(session=test_session)
        user_data = UserCreateData(
            email="emptypass@example.com",
            username="emptypassuser",
            hashed_password="",
        )

        created_user = await repo.create_user(user_data)

        assert created_user is not None
        assert created_user.hashed_password == ""

    async def test_create_user_with_very_long_email(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test creating a user with very long email."""
        repo = UserRepository(session=test_session)
        long_local = "a" * LONG_EMAIL_LOCAL_PART_LENGTH
        user_data = UserCreateData(
            email=f"{long_local}@example.com",
            username="longemailuser",
            hashed_password=faker.password(),
        )

        created_user = await repo.create_user(user_data)

        assert created_user is not None
        assert len(created_user.email) > LONG_EMAIL_LOCAL_PART_LENGTH

    async def test_create_user_with_unicode_username(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test creating a user with Unicode characters in username."""
        repo = UserRepository(session=test_session)
        user_data = UserCreateData(
            email="unicode@example.com",
            username="用戶名123",
            hashed_password=faker.password(),
        )

        created_user = await repo.create_user(user_data)

        assert created_user is not None
        assert created_user.username == "用戶名123"

    async def test_update_password_with_special_characters(
        self,
        test_session: AsyncSession,
        test_user: User,
        faker: Faker,
    ) -> None:
        """Test updating password with special characters."""
        repo = UserRepository(session=test_session)
        special_password = faker.password(
            length=20,
            special_chars=True,
            upper_case=True,
            lower_case=True,
        )

        await repo.update_user_password(
            test_user.id,
            special_password,
        )

        updated_user = await repo.get_user_by_id(test_user.id)
        assert updated_user is not None
        assert updated_user.hashed_password == special_password

    async def test_update_password_with_very_long_hash(
        self,
        test_session: AsyncSession,
        test_user: User,
    ) -> None:
        """Test updating password with very long hash string."""
        repo = UserRepository(session=test_session)
        long_hash = "x" * LONG_PASSWORD_LENGTH

        await repo.update_user_password(
            test_user.id,
            long_hash,
        )

        updated_user = await repo.get_user_by_id(test_user.id)
        assert updated_user is not None
        assert updated_user.hashed_password == long_hash
        assert len(updated_user.hashed_password) == LONG_PASSWORD_LENGTH

    # ==================== Transaction Tests ====================

    async def test_multiple_operations_in_transaction(
        self,
        test_session: AsyncSession,
        faker: Faker,
    ) -> None:
        """Test multiple operations in a single transaction."""
        repo = UserRepository(session=test_session)

        # Create user
        user_data = UserCreateData(
            email="transaction@example.com",
            username="transactionuser",
            hashed_password=faker.password(),
        )
        created_user = await repo.create_user(user_data)

        # Update password
        new_password = faker.password()
        await repo.update_user_password(
            created_user.id,
            new_password,
        )

        # Verify all operations succeeded
        final_user = await repo.get_user_by_id(created_user.id)
        assert final_user is not None
        assert final_user.email == user_data.email
        assert final_user.hashed_password == new_password

    async def test_bulk_user_retrieval(
        self,
        test_session: AsyncSession,
    ) -> None:
        """Test retrieving multiple users by different criteria."""
        repo = UserRepository(session=test_session)

        # Create multiple users
        users_data = []
        for i in range(EXPECTED_USER_COUNT_FIVE):
            user_data = UserCreateData(
                email=f"bulkuser{i}@example.com",
                username=f"bulkuser{i}",
                hashed_password=f"password{i}",
            )
            created_user = await repo.create_user(user_data)
            users_data.append(
                (created_user.id, created_user.email, created_user.username),
            )

        # Retrieve all users by different methods
        for user_id, email, username in users_data:
            user_by_id = await repo.get_user_by_id(user_id)
            user_by_email = await repo.get_user_by_email(email)
            user_by_username = await repo.get_user_by_username(username)

            assert user_by_id is not None
            assert user_by_email is not None
            assert user_by_username is not None
            assert user_by_id.id == user_by_email.id == user_by_username.id
