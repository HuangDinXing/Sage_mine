from uuid import UUID

from agents.common.context import AgentContext
from agents.common.notification import Notification
from agents.mistakes_analysis import MistakesAnalyzer
from agents.mistakes_analysis.report import generate_report
from agents.mistakes_analysis.rule_parser import rules_to_string
from db.database import Database
from models import Language, ThesisResponse
from models.analysis_task import (
    AnalysisTaskCreateData,
    AnalysisTaskResult,
    AnalysisTaskStatus,
    AnalysisTaskUpdateData,
)
from repositories.analysis_task_repository import AnalysisTaskRepository
from repositories.thesis_repository import ThesisRepository
from services.api_key_service import APIKeyService
from services.user_config_service import UserConfigService
from utils import Config
from utils.logging_config import get_logger
from utils.thesis_vector import ThesisVector

logger = get_logger(__name__)


class ThesisAnalysisService:
    def __init__(  # noqa: PLR0913
        self,
        database: Database,
        mistakes_analyzer: MistakesAnalyzer,
        api_key_service: APIKeyService,
        config: Config,
        notification: Notification,
        user_config_service: UserConfigService,
    ):
        self._database = database
        self._mistakes_analyzer = mistakes_analyzer
        self._api_key_service = api_key_service
        self._config = config
        self._notification = notification
        self._user_config_service = user_config_service

    async def _verify_thesis_ownership(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        async with self._database.get_session() as session:
            thesis_repo = ThesisRepository(session)
            thesis = await thesis_repo.get_by_id_and_user(thesis_id, user_id)
            if thesis is None:
                msg = (
                    f"Thesis {thesis_id} not found or does not belong to user {user_id}"
                )
                raise ValueError(msg)

    async def _thesis_belongs_to_user(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        async with self._database.get_session() as session:
            thesis_repo = ThesisRepository(session)
            thesis = await thesis_repo.get_by_id_and_user(thesis_id, user_id)

        return thesis is not None

    async def trigger_analysis(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> None:
        try:
            await self._verify_thesis_ownership(thesis_id, user_id)

            async with self._database.get_session() as session:
                analysis_repo = AnalysisTaskRepository(session)
                task = await analysis_repo.get_by_thesis_id(thesis_id)

                if task is None:
                    create_data = AnalysisTaskCreateData(thesis_id=thesis_id)
                    task = await analysis_repo.create(create_data)

                if task.status == AnalysisTaskStatus.PROCESSING:
                    logger.warning(
                        "analysis_already_in_progress",
                        thesis_id=str(thesis_id),
                        user_id=str(user_id),
                    )
                    return

                update_data = AnalysisTaskUpdateData(
                    thesis_id=thesis_id,
                    status=AnalysisTaskStatus.PROCESSING,
                    result=None,
                    error_message=None,
                )
                await analysis_repo.update_status(update_data)

            await self._run_analysis(thesis_id, user_id)
        except Exception as e:
            logger.exception(
                "trigger_analysis_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )
            async with self._database.get_session() as session:
                analysis_repo = AnalysisTaskRepository(session)
                update_data = AnalysisTaskUpdateData(
                    thesis_id=thesis_id,
                    status=AnalysisTaskStatus.FAILED,
                    error_message=str(e),
                )
                await analysis_repo.update_status(update_data)

    async def get_thesis_analysis(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> AnalysisTaskResult | None:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return None

        task = None

        async with self._database.get_session() as session:
            analysis_repo = AnalysisTaskRepository(session)
            task = await analysis_repo.get_by_thesis_id(thesis_id)

        if task is None:
            return None

        return AnalysisTaskResult(
            thesis_id=task.thesis_id,
            status=AnalysisTaskStatus(task.status),
            result=task.result,
            error_message=task.error_message,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )

    async def delete_thesis_analysis(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        thesis_exists = await self._thesis_belongs_to_user(thesis_id, user_id)
        if not thesis_exists:
            return False

        async with self._database.get_session() as session:
            analysis_repo = AnalysisTaskRepository(session)
            return await analysis_repo.delete_by_thesis_id(thesis_id)

    async def _run_analysis(self, thesis_id: UUID, user_id: UUID) -> None:
        try:
            await self._execute_analysis(thesis_id, user_id)
            logger.info(
                "analysis_completed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
            )
        except Exception as e:
            logger.exception(
                "analysis_execution_failed",
                thesis_id=str(thesis_id),
                user_id=str(user_id),
                error=str(e),
            )
            await self._update_task_status(
                thesis_id=thesis_id,
                status=AnalysisTaskStatus.FAILED,
                error_message=str(e),
            )

    async def _execute_analysis(self, thesis_id: UUID, user_id: UUID) -> None:
        async with self._database.get_session() as session:
            thesis_repo = ThesisRepository(session)
            db_thesis = await thesis_repo.get_by_id(thesis_id)

            if db_thesis is None:
                msg = f"Thesis {thesis_id} not found"
                raise ValueError(msg)

            thesis = ThesisResponse.model_validate(
                db_thesis,
                from_attributes=True,
            )

            # Get user's API key
            api_key = await self._api_key_service.get_api_key_for_user(
                session=session,
                user_id=user_id,
            )

            user_config = await self._user_config_service.get_or_create_config(
                session=session,
                user_id=user_id,
            )

        # Create user-specific ThesisVector instance
        thesis_vector = ThesisVector(config=self._config, api_key=api_key)

        # Convert string to Language enum
        user_language = Language(user_config.language)

        # Convert custom_rules back to string format for AgentContext
        custom_rules_str = None
        if user_config.custom_rules:
            custom_rules_str = rules_to_string(user_config.custom_rules)

        # Execute analysis with user-specific instance
        mistakes = await self._mistakes_analyzer.ainvoke(
            context=AgentContext(
                client_id=None,
                user_id=user_id,
                api_key=api_key,
                thesis=thesis,
                thesis_vector=thesis_vector,
                notification=self._notification,
                language=user_language,
                custom_rules=custom_rules_str,
            ),
        )

        report = generate_report(mistakes)

        await self._update_task_status(
            thesis_id=thesis_id,
            status=AnalysisTaskStatus.COMPLETED,
            result=report,
        )

    async def _update_task_status(
        self,
        thesis_id: UUID,
        status: AnalysisTaskStatus,
        result: str | None = None,
        error_message: str | None = None,
    ) -> None:
        async with self._database.get_session() as session:
            repo = AnalysisTaskRepository(session)
            update_data = AnalysisTaskUpdateData(
                thesis_id=thesis_id,
                status=status,
                result=result,
                error_message=error_message,
            )
            await repo.update_status(update_data)
