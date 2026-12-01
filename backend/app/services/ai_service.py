"""
app/services/ai_service.py
──────────────────────────
PURPOSE:
  Phase 9 — AI Service integrating Google Gemini API.
  Provides 3 intelligent QA capabilities:
    1. generate_test_cases() — Synthesizes structured test cases from requirements
    2. analyze_root_cause() — Diagnoses failing test runs and error tracebacks
    3. enhance_bug_description() — Polishes rough bug notes into standard QA defect tickets

FEATURES:
  - Multi-model fallback chain: if a model hits quota limits (429) or is unavailable,
    it automatically attempts the next model in the list seamlessly.
  - Strict JSON output parsing and markdown code fence cleaning.
  - Thread-pool safe synchronous execution for FastAPI.
"""

import json
import logging
import re
from typing import Any, Dict, Tuple

import google.generativeai as genai
from fastapi import HTTPException, status

from app.core.config import settings
from app.schemas.ai import (
    AnalyzeRootCauseRequest,
    AnalyzeRootCauseResponse,
    EnhanceBugRequest,
    EnhanceBugResponse,
    GenerateTestCasesRequest,
    GenerateTestCasesResponse,
    GeneratedTestCase,
    GeneratedTestStep,
)

logger = logging.getLogger(__name__)


def _clean_json_text(text: str) -> str:
    """
    Strips markdown code fences (```json ... ```) if Gemini includes them.
    Ensures safe parsing with json.loads().
    """
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text


class AIService:
    """
    Orchestrates prompt engineering, Gemini API communication, response validation,
    and automatic model fallback switching.
    """

    MODELS = [
        "gemini-3.8-flash",
        "gemini-2.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-flash-latest",
    ]

    def _get_model(self, model_name: str = "") -> genai.GenerativeModel:
        """
        Validates API key and initializes GenerativeModel configured for JSON responses.
        Raises HTTP 503 if GEMINI_API_KEY is missing or blank.
        """
        api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Gemini API key is not configured. Please add GEMINI_API_KEY to your backend/.env file."
            )

        genai.configure(api_key=api_key)
        target = model_name or self.MODELS[0]
        return genai.GenerativeModel(
            model_name=target,
            generation_config={"response_mime_type": "application/json"}
        )

    def _generate_with_fallback(self, prompt: str) -> Tuple[str, str]:
        """
        Executes content generation across the fallback model chain.
        If a model fails due to 429 quota exhaustion or 404 deprecation,
        it automatically falls back to the next model in self.MODELS.
        Returns: (raw_response_text, model_name_that_succeeded)
        """
        last_error = None
        for model_name in self.MODELS:
            try:
                model = self._get_model(model_name)
                response = model.generate_content(prompt)
                if response and response.text:
                    logger.info(f"AI response generated successfully using model: {model_name}")
                    return response.text, model_name
            except HTTPException:
                raise
            except Exception as exc:
                last_error = exc
                logger.warning(f"Model '{model_name}' failed: {exc}. Trying next fallback...")
                continue

        logger.error(f"All candidate models {self.MODELS} failed. Last error: {last_error}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to communicate with AI service across all fallback models: {str(last_error)}"
        )

    def generate_test_cases(self, req: GenerateTestCasesRequest) -> GenerateTestCasesResponse:
        """
        Synthesizes structured test cases based on user requirements or user stories.
        """
        prompt = f"""
You are a Principal Software Quality Assurance Engineer.
Analyze the following software requirement specification and generate exactly {req.count} comprehensive test cases.
Ensure a strong mix of:
- Positive/Happy path tests
- Negative/Validation error tests
- Edge cases or boundary conditions

Requirement:
\"\"\"{req.requirement_text}\"\"\"

You MUST respond with a single valid JSON object strictly matching this schema:
{{
  "test_cases": [
    {{
      "title": "Concise test case title",
      "description": "Clear explanation of what is tested and why",
      "test_type": "functional",
      "priority": "medium",
      "preconditions": "Required preconditions or environment setup",
      "steps": [
        {{
          "step_number": 1,
          "action": "Action performed by user or system",
          "expected_result": "Expected behavior or UI feedback"
        }}
      ]
    }}
  ]
}}
Allowed values for test_type: "functional", "regression", "edge_case", "security"
Allowed values for priority: "critical", "high", "medium", "low"
"""

        try:
            raw_text, used_model = self._generate_with_fallback(prompt)
            clean_text = _clean_json_text(raw_text)
            data = json.loads(clean_text)

            test_cases_raw = data.get("test_cases", [])
            test_cases = [GeneratedTestCase(**tc) for tc in test_cases_raw]

            return GenerateTestCasesResponse(
                test_cases=test_cases,
                count=len(test_cases),
                model_used=used_model
            )
        except json.JSONDecodeError as jde:
            logger.error(f"Failed to decode Gemini JSON response: {jde}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned an invalid response format. Please try again."
            )
        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error calling Gemini API: {exc}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to communicate with AI service: {str(exc)}"
            )

    def analyze_root_cause(self, req: AnalyzeRootCauseRequest) -> AnalyzeRootCauseResponse:
        """
        Analyzes failure logs, stack traces, and test context to diagnose root cause and recommend fixes.
        """
        expected = req.expected_behavior or "Standard expected test assertion"
        prompt = f"""
You are a Staff Reliability Engineer and QA Automation Specialist.
Analyze the following failing test execution and traceback.
Identify the exact root cause, provide ranked probable causes, actionable fix recommendations, and prevention tips.

Test Name: {req.test_name}
Expected Behavior: {expected}
Failure Log / Traceback:
\"\"\"{req.failure_log}\"\"\"

You MUST respond with a single valid JSON object strictly matching this schema:
{{
  "summary": "Clear, concise 1-2 sentence diagnosis of the failure",
  "probable_causes": [
    "Primary cause with explanation",
    "Secondary factor or environmental issue"
  ],
  "suggested_fixes": [
    "Concrete code or configuration fix 1",
    "Concrete fix 2"
  ],
  "prevention_tips": [
    "Best practice or regression test advice to prevent this issue in the future"
  ]
}}
"""

        try:
            raw_text, used_model = self._generate_with_fallback(prompt)
            clean_text = _clean_json_text(raw_text)
            data = json.loads(clean_text)

            return AnalyzeRootCauseResponse(
                test_name=req.test_name,
                summary=data.get("summary", "Root cause identified from logs"),
                probable_causes=data.get("probable_causes", []),
                suggested_fixes=data.get("suggested_fixes", []),
                prevention_tips=data.get("prevention_tips", []),
                model_used=used_model
            )
        except json.JSONDecodeError as jde:
            logger.error(f"Failed to decode Gemini JSON response: {jde}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned an invalid diagnosis format. Please try again."
            )
        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error calling Gemini API: {exc}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to communicate with AI service: {str(exc)}"
            )

    def enhance_bug_description(self, req: EnhanceBugRequest) -> EnhanceBugResponse:
        """
        Converts a brief or informal bug report into an industry-standard QA defect report.
        """
        notes = req.raw_notes or "None provided"
        prompt = f"""
You are a Senior QA Engineer.
Transform the following rough bug report into a polished, professional defect report following standard software QA practices.

Brief Bug Title: {req.bug_title}
Tester Notes: {notes}

You MUST respond with a single valid JSON object strictly matching this schema:
{{
  "enhanced_title": "[Module/Area] Concise, descriptive defect title",
  "description": "Comprehensive explanation of the bug, its scope, and user impact",
  "steps_to_reproduce": [
    "1. Navigate to ...",
    "2. Perform ...",
    "3. Observe ..."
  ],
  "expected_result": "What should happen according to product specs",
  "actual_result": "What actually happens during the defect occurrence",
  "suggested_severity": "medium"
}}
Allowed values for suggested_severity: "critical", "high", "medium", "low"
"""

        try:
            raw_text, used_model = self._generate_with_fallback(prompt)
            clean_text = _clean_json_text(raw_text)
            data = json.loads(clean_text)

            return EnhanceBugResponse(
                enhanced_title=data.get("enhanced_title", req.bug_title),
                description=data.get("description", "Enhanced bug description"),
                steps_to_reproduce=data.get("steps_to_reproduce", []),
                expected_result=data.get("expected_result", "Expected standard functionality"),
                actual_result=data.get("actual_result", "Observed unexpected error"),
                suggested_severity=data.get("suggested_severity", "medium"),
                model_used=used_model
            )
        except json.JSONDecodeError as jde:
            logger.error(f"Failed to decode Gemini JSON response: {jde}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned an invalid bug format. Please try again."
            )
        except HTTPException:
            raise
        except Exception as exc:
            logger.error(f"Error calling Gemini API: {exc}")
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to communicate with AI service: {str(exc)}"
            )


# Singleton instance for easy import across endpoints
ai_service = AIService()
