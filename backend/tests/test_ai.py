"""
tests/test_ai.py
────────────────
PURPOSE:
  Phase 9 automated unit tests for AI Test Case Synthesis & Root-Cause Intelligence.
  7 fast, mocked tests:
    1. test_generate_test_cases_success — Verifies structured test case synthesis
    2. test_generate_test_cases_missing_key — Verifies 503 error when GEMINI_API_KEY is not configured
    3. test_analyze_root_cause_success — Verifies failure log diagnosis and actionable fixes
    4. test_analyze_root_cause_invalid_json — Verifies 502 error when AI returns malformed JSON
    5. test_enhance_bug_success — Verifies bug title enhancement and reproduction steps
    6. test_schema_validations — Verifies Pydantic min_length validation on inputs
    7. test_clean_json_markdown_fences — Verifies markdown fence stripping helper
"""

import json
from unittest.mock import MagicMock, patch
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.config import settings
from app.schemas.ai import (
    AnalyzeRootCauseRequest,
    EnhanceBugRequest,
    GenerateTestCasesRequest,
)
from app.services.ai_service import AIService, _clean_json_text


@pytest.fixture
def ai_service():
    return AIService()


# ── 1. Test Case Generation ───────────────────────────────────────────────────

def test_generate_test_cases_success(ai_service):
    """Verifies that generate_test_cases parses Gemini's JSON into typed test cases."""
    mock_payload = {
        "test_cases": [
            {
                "title": "Verify password reset with valid email",
                "description": "User requests a reset link and receives a token valid for 15 minutes",
                "test_type": "functional",
                "priority": "high",
                "preconditions": "User account exists in system",
                "steps": [
                    {
                        "step_number": 1,
                        "action": "Navigate to /forgot-password",
                        "expected_result": "Password reset form displays"
                    },
                    {
                        "step_number": 2,
                        "action": "Enter registered email and click Submit",
                        "expected_result": "Success banner displays and email is dispatched"
                    }
                ]
            }
        ]
    }

    mock_response = MagicMock()
    mock_response.text = json.dumps(mock_payload)

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response

    with patch.object(ai_service, "_get_model", return_value=mock_model):
        req = GenerateTestCasesRequest(
            requirement_text="Users must be able to reset password with an email link valid for 15 minutes.",
            count=1
        )
        res = ai_service.generate_test_cases(req)

        assert res.count == 1
        assert len(res.test_cases) == 1
        assert res.test_cases[0].title == "Verify password reset with valid email"
        assert res.test_cases[0].priority == "high"
        assert len(res.test_cases[0].steps) == 2
        assert res.test_cases[0].steps[0].step_number == 1
        assert res.model_used == "gemini-3.8-flash"


def test_generate_test_cases_missing_key(ai_service):
    """Verifies that missing GEMINI_API_KEY raises HTTP 503 Service Unavailable."""
    with patch.object(settings, "GEMINI_API_KEY", ""):
        req = GenerateTestCasesRequest(
            requirement_text="Allow users to export report to PDF.",
            count=2
        )
        with pytest.raises(HTTPException) as exc_info:
            ai_service.generate_test_cases(req)

        assert exc_info.value.status_code == 503
        assert "Gemini API key is not configured" in exc_info.value.detail


# ── 2. Root-Cause Analysis ────────────────────────────────────────────────────

def test_analyze_root_cause_success(ai_service):
    """Verifies that analyze_root_cause parses diagnosis, causes, and fixes."""
    mock_payload = {
        "summary": "Database connection refused on port 5432 due to missing credentials.",
        "probable_causes": [
            "PostgreSQL service is stopped or restarting",
            "DATABASE_URL password field is empty"
        ],
        "suggested_fixes": [
            "Verify PostgreSQL is running via `Get-Service *postgres*`",
            "Update backend/.env with the correct password"
        ],
        "prevention_tips": [
            "Add pre-startup health checks for database connectivity"
        ]
    }

    mock_response = MagicMock()
    mock_response.text = json.dumps(mock_payload)

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response

    with patch.object(ai_service, "_get_model", return_value=mock_model):
        req = AnalyzeRootCauseRequest(
            test_name="test_user_registration",
            failure_log="psycopg.OperationalError: connection to server at 127.0.0.1 failed: no password supplied",
            expected_behavior="User should be created in the database"
        )
        res = ai_service.analyze_root_cause(req)

        assert res.test_name == "test_user_registration"
        assert "Database connection refused" in res.summary
        assert len(res.probable_causes) == 2
        assert len(res.suggested_fixes) == 2
        assert len(res.prevention_tips) == 1


def test_analyze_root_cause_invalid_json(ai_service):
    """Verifies that malformed LLM response raises HTTP 502 Bad Gateway."""
    mock_response = MagicMock()
    mock_response.text = "This is not valid JSON string at all."

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response

    with patch.object(ai_service, "_get_model", return_value=mock_model):
        req = AnalyzeRootCauseRequest(
            test_name="test_checkout_button",
            failure_log="AssertionError: Expected 200 OK but received 500 Internal Server Error"
        )
        with pytest.raises(HTTPException) as exc_info:
            ai_service.analyze_root_cause(req)

        assert exc_info.value.status_code == 502
        assert "invalid diagnosis format" in exc_info.value.detail


# ── 3. Bug Description Enhancement ───────────────────────────────────────────

def test_enhance_bug_success(ai_service):
    """Verifies that enhance_bug_description returns a complete QA defect ticket."""
    mock_payload = {
        "enhanced_title": "[Checkout] Order submission fails with empty cart exception",
        "description": "Clicking the checkout button with 0 items causes an unhandled exception.",
        "steps_to_reproduce": [
            "1. Open the storefront",
            "2. Navigate directly to /checkout with an empty cart",
            "3. Observe uncaught TypeError"
        ],
        "expected_result": "Redirect to cart page with 'Your cart is empty' warning",
        "actual_result": "Page displays HTTP 500 error screen",
        "suggested_severity": "high"
    }

    mock_response = MagicMock()
    mock_response.text = json.dumps(mock_payload)

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response

    with patch.object(ai_service, "_get_model", return_value=mock_model):
        req = EnhanceBugRequest(
            bug_title="Checkout crashes on empty cart",
            raw_notes="User clicked checkout when cart was empty and saw 500"
        )
        res = ai_service.enhance_bug_description(req)

        assert "[Checkout]" in res.enhanced_title
        assert len(res.steps_to_reproduce) == 3
        assert res.suggested_severity == "high"
        assert res.expected_result.startswith("Redirect to cart")


# ── 4. Input Validations & Utilities ──────────────────────────────────────────

def test_schema_validations():
    """Verifies Pydantic validation rejects too-short inputs."""
    # Requirement text too short (< 10 chars)
    with pytest.raises(ValidationError):
        GenerateTestCasesRequest(requirement_text="Too short")

    # Bug title too short (< 5 chars)
    with pytest.raises(ValidationError):
        EnhanceBugRequest(bug_title="Bug")


def test_clean_json_markdown_fences():
    """Verifies markdown code block stripping helper."""
    raw = "```json\n{\"key\": \"value\"}\n```"
    cleaned = _clean_json_text(raw)
    assert cleaned == "{\"key\": \"value\"}"
    data = json.loads(cleaned)
    assert data["key"] == "value"
