from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from dependency_injector import containers, providers

if TYPE_CHECKING:
    from langchain_classic.storage import InMemoryStore

    from agents.chat.agent import Agent
    from agents.common.checkpoint_manager import CheckpointManager
    from agents.common.notification import Notification
    from agents.parser.thesis_parser import ThesisParser
    from agents.review.baselines.liang_adapted_baseline_reviewer import (
        LiangAdaptedBaselineReviewer,
    )
    from agents.review.baselines.pure_llm_reviewer import PureLLMReviewer
    from agents.review.review_orchestrator import ReviewOrchestrator
    from agents.review.review_task_runner import ReviewTaskRunner
    from agents.review.reviewer import Reviewer
    from services.review_service import ReviewService
    from services.upload_service import UploadService
    from utils.config import Config
    from utils.converter import PdfConverter
    from utils.jwt_util import JWTUtil
    from utils.markdown_parser import (
        DoclingMarkdownParser,
        MarkdownParserFactory,
        MarkerMarkdownParser,
        MineruPipelineMarkdownParser,
        MineruVlmHighMarkdownParser,
        MineruVlmMarkdownParser,
    )


class ApplicationContainer(containers.DeclarativeContainer):
    # ==========================================================================
    # Core Services (Singletons)
    # ==========================================================================
    config: providers.Singleton[Config] = providers.Singleton("utils.config.Config")

    # Database - conditionally select based on environment
    database: providers.Selector = providers.Selector(
        config.provided.environment,
        testing=providers.Singleton("db.sqlite.SqliteDatabase"),
        dev=providers.Singleton("db.postgres.PostgresDataBase", config=config),
        prod=providers.Singleton("db.postgres.PostgresDataBase", config=config),
    )

    http_client: providers.Singleton[httpx.AsyncClient] = providers.Singleton(
        httpx.AsyncClient,
        timeout=httpx.Timeout(30.0),
    )

    # ==========================================================================
    # JWT Util
    # ==========================================================================
    jwt_util: providers.Singleton[JWTUtil] = providers.Singleton(
        "utils.jwt_util.JWTUtil",
        config=config,
    )

    # ==========================================================================
    # Checkpoint Manager
    # ==========================================================================
    checkpoint_manager: providers.Singleton[CheckpointManager] = providers.Singleton(
        "agents.common.checkpoint_manager.CheckpointManager",
        config=config,
    )

    # ==========================================================================
    # Markdown Parsers & PDF Converter
    # ==========================================================================
    docling_markdown_parser: providers.Singleton[DoclingMarkdownParser] = (
        providers.Singleton(
            "utils.markdown_parser.backends.docling.DoclingMarkdownParser",
        )
    )
    marker_markdown_parser: providers.Singleton[MarkerMarkdownParser] = (
        providers.Singleton(
            "utils.markdown_parser.backends.marker.MarkerMarkdownParser",
        )
    )
    mineru_pipeline_markdown_parser: providers.Singleton[
        MineruPipelineMarkdownParser
    ] = providers.Singleton(
        "utils.markdown_parser.backends.mineru_pipeline.MineruPipelineMarkdownParser",
    )
    mineru_vlm_markdown_parser: providers.Singleton[MineruVlmMarkdownParser] = (
        providers.Singleton(
            "utils.markdown_parser.backends.mineru_vlm.MineruVlmMarkdownParser",
            backend=config.provided.mineru_vlm_backend,
            server_url=config.provided.mineru_vlm_server_url,
        )
    )
    mineru_vlm_high_markdown_parser: providers.Singleton[
        MineruVlmHighMarkdownParser
    ] = providers.Singleton(
        "utils.markdown_parser.backends.mineru_vlm.MineruVlmHighMarkdownParser",
        backend=config.provided.mineru_vlm_backend,
        server_url=config.provided.mineru_vlm_server_url,
    )
    markdown_parser_factory: providers.Singleton[MarkdownParserFactory] = (
        providers.Singleton(
            "utils.markdown_parser.factory.MarkdownParserFactory",
            docling_parser=docling_markdown_parser,
            marker_parser=marker_markdown_parser,
            mineru_pipeline_parser=mineru_pipeline_markdown_parser,
            mineru_vlm_parser=mineru_vlm_markdown_parser,
            mineru_vlm_high_parser=mineru_vlm_high_markdown_parser,
        )
    )
    pdf_converter: providers.Singleton[PdfConverter] = providers.Singleton(
        "utils.converter.pdf_converter.PdfConverter",
    )

    # Model name providers for runtime per-user model creation
    large_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.large_llm_model,
        config,
    )
    medium_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.medium_llm_model,
        config,
    )
    small_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.small_llm_model,
        config,
    )
    summarization_model_name: providers.Callable[str] = providers.Callable(
        lambda cfg: cfg.small_llm_model,
        config,
    )

    # ==========================================================================
    # Notification
    # ==========================================================================
    notification: providers.Singleton[Notification] = providers.Singleton(
        "agents.common.notification.Notification",
    )

    # ==========================================================================
    # Agents
    # ==========================================================================
    thesis_store: providers.Singleton[InMemoryStore] = providers.Singleton(
        "langgraph.store.memory.InMemoryStore",
    )
    agent: providers.Singleton[Agent] = providers.Singleton(
        "agents.chat.agent.Agent",
        model_name=medium_model_name,
        checkpoint_manager=checkpoint_manager,
        notification=notification,
        config=config,
        database=database,
        store=thesis_store,
    )

    # ==========================================================================
    # Thesis Parser
    # ==========================================================================
    thesis_parser: providers.Singleton[ThesisParser] = providers.Singleton(
        "agents.parser.thesis_parser.ThesisParser",
    )

    # ==========================================================================
    # Review Agents
    # ==========================================================================
    reviewer: providers.Factory[Reviewer] = providers.Factory(
        "agents.review.reviewer.Reviewer",
        store=thesis_store,
    )
    review_orchestrator: providers.Factory[ReviewOrchestrator] = providers.Factory(
        "agents.review.review_orchestrator.ReviewOrchestrator",
        reviewer=reviewer,
        store=thesis_store,
        checkpoint_manager=checkpoint_manager,
        config=config,
    )
    # Baseline reviewers kept for offline experiments; no longer wired into the
    # review run (ReviewTaskRunner only launches the agent orchestrator).
    pure_llm_reviewer: providers.Factory[PureLLMReviewer] = providers.Factory(
        "agents.review.baselines.pure_llm_reviewer.PureLLMReviewer",
        config=config,
    )
    liang_adapted_baseline_reviewer: providers.Factory[LiangAdaptedBaselineReviewer] = (
        providers.Factory(
            "agents.review.baselines.liang_adapted_baseline_reviewer.LiangAdaptedBaselineReviewer",
            config=config,
        )
    )

    # ==========================================================================
    # Background Services (manage their own sessions)
    # ==========================================================================
    upload_service: providers.Singleton[UploadService] = providers.Singleton(
        "services.upload_service.UploadService",
        thesis_parser=thesis_parser,
        markdown_parser_factory=markdown_parser_factory,
        pdf_converter=pdf_converter,
        database=database,
        config=config,
    )

    review_task_runner: providers.Singleton[ReviewTaskRunner] = providers.Singleton(
        "agents.review.review_task_runner.ReviewTaskRunner",
        database=database,
        review_orchestrator=review_orchestrator,
        checkpoint_manager=checkpoint_manager,
    )

    review_service: providers.Singleton[ReviewService] = providers.Singleton(
        "services.review_service.ReviewService",
        database=database,
        runner=review_task_runner,
    )
