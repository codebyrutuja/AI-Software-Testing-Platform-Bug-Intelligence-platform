"""
app/api/v1/endpoints/ai.py
──────────────────────────
PURPOSE:
  Phase 9 — Endpoints for AI Test Case Synthesis & Root-Cause Intelligence.

ROUTES:
  POST /api/v1/ai/generate-test-cases  → Synthesizes test cases from requirement text
  POST /api/v1/ai/analyze-root-cause   → Diagnoses test failures from logs/tracebacks
  POST /api/v1/ai/enhance-bug          → Polishes brief bug titles into full QA tickets

SECURITY:
  All routes require a valid JWT (get_current_active_user dependency).
"""

import logging
from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_current_active_user
from app.models.user import User
from app.schemas.ai import (
    AnalyzeRootCauseRequest,
    AnalyzeRootCauseResponse,
    EnhanceBugRequest,
    EnhanceBugResponse,
    GenerateTestCasesRequest,
    GenerateTestCasesResponse,
)
from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/generate-test-cases",
    response_model=GenerateTestCasesResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate test cases from requirement",
    description="Uses Gemini 1.5 Flash to automatically synthesize comprehensive test cases with steps.",
)
def generate_test_cases(
    payload: GenerateTestCasesRequest,
    current_user: User = Depends(get_current_active_user),
) -> GenerateTestCasesResponse:
    """
    Receives requirement specification text and returns an AI-generated array of test cases.
    """
    logger.info(f"User {current_user.email} requested AI test case generation (count={payload.count})")
    return ai_service.generate_test_cases(payload)


@router.post(
    "/analyze-root-cause",
    response_model=AnalyzeRootCauseResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze failing test root cause",
    description="Uses Gemini 1.5 Flash to diagnose stack traces and error logs, providing actionable fixes.",
)
def analyze_root_cause(
    payload: AnalyzeRootCauseRequest,
    current_user: User = Depends(get_current_active_user),
) -> AnalyzeRootCauseResponse:
    """
    Receives failure logs and test details, returning root-cause diagnosis and suggested fixes.
    """
    logger.info(f"User {current_user.email} requested AI root-cause analysis for test '{payload.test_name}'")
    return ai_service.analyze_root_cause(payload)


@router.post(
    "/enhance-bug",
    response_model=EnhanceBugResponse,
    status_code=status.HTTP_200_OK,
    summary="Enhance bug report description",
    description="Uses Gemini 1.5 Flash to convert informal bug notes into structured defect reports.",
)
def enhance_bug(
    payload: EnhanceBugRequest,
    current_user: User = Depends(get_current_active_user),
) -> EnhanceBugResponse:
    """
    Receives rough bug notes and returns a professional QA bug report template.
    """
    logger.info(f"User {current_user.email} requested AI bug enhancement for title '{payload.bug_title}'")
    return ai_service.enhance_bug_description(payload)
