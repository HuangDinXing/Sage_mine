from sqlalchemy.ext.asyncio import AsyncSession

from repositories.affiliation_repository import AffiliationRepository
from repositories.conversation_repository import ConversationRepository
from repositories.image_repository import ImageRepository
from repositories.review_task_repository import ReviewTaskRepository
from repositories.thesis_repository import ThesisRepository
from repositories.user_config_repository import UserConfigRepository
from repositories.user_repository import UserRepository


class UnitOfWork:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.users = UserRepository(session)
        self.affiliations = AffiliationRepository(session)
        self.theses = ThesisRepository(session)
        self.images = ImageRepository(session)
        self.conversations = ConversationRepository(session)
        self.review_tasks = ReviewTaskRepository(session)
        self.user_configs = UserConfigRepository(session)
