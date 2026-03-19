"""Service dependency type aliases for FastAPI DI."""

from typing import Annotated

from dependency_injector.wiring import Provide
from fastapi import Depends

from containers import ApplicationContainer
from services.export_service import ExportService
from services.image_service import ImageService
from services.review_service import ReviewService
from services.thesis_service import ThesisService
from services.upload_service import UploadService
from services.user_config_service import UserConfigService

ThesisServiceDepend = Annotated[
    ThesisService,
    Depends(Provide[ApplicationContainer.thesis_service]),
]

ExportServiceDepend = Annotated[
    ExportService,
    Depends(Provide[ApplicationContainer.export_service]),
]

ReviewServiceDepend = Annotated[
    ReviewService,
    Depends(Provide[ApplicationContainer.review_service]),
]

ImageServiceDepend = Annotated[
    ImageService,
    Depends(Provide[ApplicationContainer.image_service]),
]

UploadServiceDepend = Annotated[
    UploadService,
    Depends(Provide[ApplicationContainer.upload_service]),
]

UserConfigServiceDepend = Annotated[
    UserConfigService,
    Depends(Provide[ApplicationContainer.user_config_service]),
]
