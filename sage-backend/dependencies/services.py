"""Service dependency factories for FastAPI DI (request-scoped)."""

from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends

from agents.chat.agent import Agent
from agents.common.checkpoint_manager import CheckpointManager
from core.containers import ApplicationContainer
from dependencies.uow import UoW
from services.affiliation_service import AffiliationService
from services.auth_service import AuthService
from services.conversation_service import ConversationService
from services.export_service import ExportService
from services.image_service import ImageService
from services.review_service import ReviewService
from services.thesis_service import ThesisService
from services.upload_service import UploadService
from services.user_config_service import UserConfigService
from utils import Config
from utils.jwt_util import JWTUtil

# --- Simple services (UoW only) ---


def get_affiliation_service(uow: UoW) -> AffiliationService:
    return AffiliationService(uow)


def get_user_config_service(uow: UoW) -> UserConfigService:
    return UserConfigService(uow)


def get_image_service(uow: UoW) -> ImageService:
    return ImageService(uow)


# --- Services with Singleton dependencies ---


@inject
def get_auth_service(
    uow: UoW,
    jwt_util: Annotated[JWTUtil, Depends(Provide[ApplicationContainer.jwt_util])],
) -> AuthService:
    return AuthService(uow=uow, jwt_util=jwt_util)


@inject
def get_thesis_service(
    uow: UoW,
    config: Annotated[Config, Depends(Provide[ApplicationContainer.config])],
    user_config_service: Annotated[UserConfigService, Depends(get_user_config_service)],
) -> ThesisService:
    return ThesisService(
        uow=uow,
        config=config,
        user_config_service=user_config_service,
    )


@inject
def get_conversation_service(
    uow: UoW,
    checkpoint_manager: Annotated[
        CheckpointManager,
        Depends(Provide[ApplicationContainer.checkpoint_manager]),
    ],
    agent: Annotated[Agent, Depends(Provide[ApplicationContainer.agent])],
) -> ConversationService:
    return ConversationService(
        uow=uow,
        checkpoint_manager=checkpoint_manager,
        agent=agent,
    )


# --- Composite services (depend on other request-scoped services) ---


def get_export_service(
    thesis_service: Annotated[ThesisService, Depends(get_thesis_service)],
    affiliation_service: Annotated[
        AffiliationService,
        Depends(get_affiliation_service),
    ],
) -> ExportService:
    return ExportService(
        thesis_service=thesis_service,
        affiliation_service=affiliation_service,
    )


# --- Type aliases for router injection ---

AffiliationServiceDep = Annotated[AffiliationService, Depends(get_affiliation_service)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserConfigServiceDep = Annotated[UserConfigService, Depends(get_user_config_service)]
ThesisServiceDep = Annotated[ThesisService, Depends(get_thesis_service)]
ImageServiceDep = Annotated[ImageService, Depends(get_image_service)]
ConversationServiceDep = Annotated[
    ConversationService,
    Depends(get_conversation_service),
]
ExportServiceDep = Annotated[ExportService, Depends(get_export_service)]

# --- Background services (remain in container as Singletons) ---


@inject
def get_review_service(
    review_service: Annotated[
        ReviewService,
        Depends(Provide[ApplicationContainer.review_service]),
    ],
) -> ReviewService:
    return review_service


@inject
def get_upload_service(
    upload_service: Annotated[
        UploadService,
        Depends(Provide[ApplicationContainer.upload_service]),
    ],
) -> UploadService:
    return upload_service


ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]
UploadServiceDep = Annotated[UploadService, Depends(get_upload_service)]
