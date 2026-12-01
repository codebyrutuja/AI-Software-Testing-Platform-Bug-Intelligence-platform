"""
app/schemas/ai.py
─────────────────
PURPOSE:
  Phase 9 — Pydantic request and response schemas for AI features:
  1. Test Case Synthesis (Generate test cases from requirement text)
  2. Root-Cause Intelligence (Analyze failure logs and recommend fixes)
  3. Bug Description Enhancement (Expand brief bug titles into structured reports)
"""

from typing import List, Optional
from pydantic import BaseModel, Field


# ── 1. AI Test Case Synthesis ─────────────────────────────────────────────────

class GeneratedTestStep(BaseModel):
    step_number: int = Field(..., description="Order of the step starting at 1")
    action: str = Field(..., description="Action the tester performs")
    expected_result: str = Field(..., description="Expected system outcome for this step")


class GeneratedTestCase(BaseModel):
    title: str = Field(..., description="Concise title for the test case")
    description: str = Field(..., description="Detailed description of what is tested")
    test_type: str = Field(default="functional", description="functional, regression, edge_case, or security")
    priority: str = Field(default="medium", description="critical, high, medium, or low")
    preconditions: Optional[str] = Field(default=None, description="Setup or state required before test execution")
    steps: List[GeneratedTestStep] = Field(default_factory=list, description="Ordered test steps")


class GenerateTestCasesRequest(BaseModel):
    requirement_text: str = Field(
        ...,
        min_length=10,
        description="The requirement, feature specification, or user story text",
        examples=["Users must be able to reset their password via an email link valid for 15 minutes."]
    )
    count: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Number of test cases to generate (1 to 10)"
    )


class GenerateTestCasesResponse(BaseModel):
    test_cases: List[GeneratedTestCase]
    model_used: str = "gemini-3.8-flash"
    count: int


# ── 2. AI Root-Cause Intelligence ─────────────────────────────────────────────

class AnalyzeRootCauseRequest(BaseModel):
    test_name: str = Field(..., description="Name or identifier of the failing test")
    failure_log: str = Field(
        ...,
        min_length=10,
        description="Raw error output, stack trace, or failure notes from the test run"
    )
    expected_behavior: Optional[str] = Field(
        default=None,
        description="What the test expected to happen vs what actually occurred"
    )


class AnalyzeRootCauseResponse(BaseModel):
    test_name: str
    summary: str = Field(..., description="High-level diagnosis of why the test failed")
    probable_causes: List[str] = Field(default_factory=list, description="Ranked list of likely root causes")
    suggested_fixes: List[str] = Field(default_factory=list, description="Actionable steps or code fixes to resolve the issue")
    prevention_tips: List[str] = Field(default_factory=list, description="Best practices to prevent this regression in the future")
    model_used: str = "gemini-3.8-flash"


# ── 3. AI Bug Description Enhancement ────────────────────────────────────────

class EnhanceBugRequest(BaseModel):
    bug_title: str = Field(
        ...,
        min_length=5,
        description="Short title or summary of the bug",
        examples=["Checkout button crashes when cart is empty"]
    )
    raw_notes: Optional[str] = Field(
        default=None,
        description="Optional informal notes, error messages, or context from the tester"
    )


class EnhanceBugResponse(BaseModel):
    enhanced_title: str = Field(..., description="Clean, professional bug title following QA conventions")
    description: str = Field(..., description="Detailed, structured bug description")
    steps_to_reproduce: List[str] = Field(default_factory=list, description="Step-by-step reproduction instructions")
    expected_result: str = Field(..., description="What should happen")
    actual_result: str = Field(..., description="What actually happens")
    suggested_severity: str = Field(default="medium", description="critical, high, medium, or low")
    model_used: str = "gemini-3.8-flash"
