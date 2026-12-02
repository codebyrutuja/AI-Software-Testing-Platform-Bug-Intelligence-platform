import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatTabsModule } from '@angular/material/tabs';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatChipsModule } from '@angular/material/chips';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatDividerModule } from '@angular/material/divider';

import {
  AiService,
  AnalyzeRootCauseResponse,
  EnhanceBugResponse,
  GeneratedTestCase,
} from '../../core/services/ai.service';

@Component({
  selector: 'app-ai-assistant',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    MatTabsModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatProgressSpinnerModule,
    MatChipsModule,
    MatTooltipModule,
    MatDividerModule,
  ],
  templateUrl: './ai-assistant.component.html',
  styleUrl: './ai-assistant.component.scss',
})
export class AiAssistantComponent {
  // ── Tab 1: Test Case Synthesis ──────────────────────────────────────────────
  requirementText = '';
  testCaseCount = 3;
  isGeneratingTests = false;
  testGenError = '';
  generatedTestCases: GeneratedTestCase[] | null = null;
  testsCopied = false;

  // ── Tab 2: Root-Cause Intelligence ──────────────────────────────────────────
  testName = '';
  failureLog = '';
  expectedBehavior = '';
  isAnalyzingRootCause = false;
  rootCauseError = '';
  rootCauseResult: AnalyzeRootCauseResponse | null = null;
  rootCauseCopied = false;

  // ── Tab 3: Bug Enhancer ─────────────────────────────────────────────────────
  bugTitle = '';
  rawNotes = '';
  isEnhancingBug = false;
  bugEnhanceError = '';
  enhancedBugResult: EnhanceBugResponse | null = null;
  bugCopied = false;

  constructor(private aiService: AiService) {}

  // ── Action: Generate Test Cases ─────────────────────────────────────────────
  onGenerateTestCases(): void {
    if (!this.requirementText.trim() || this.requirementText.trim().length < 10) {
      this.testGenError = 'Please enter a requirement description of at least 10 characters.';
      return;
    }

    this.testGenError = '';
    this.isGeneratingTests = true;
    this.generatedTestCases = null;

    this.aiService
      .generateTestCases({
        requirement_text: this.requirementText.trim(),
        count: this.testCaseCount,
      })
      .subscribe({
        next: (res) => {
          this.generatedTestCases = res.test_cases;
          this.isGeneratingTests = false;
        },
        error: (err) => {
          this.isGeneratingTests = false;
          this.testGenError =
            err.error?.detail || 'Failed to generate test cases. Please ensure GEMINI_API_KEY is configured in backend/.env.';
        },
      });
  }

  resetTestCases(): void {
    this.requirementText = '';
    this.generatedTestCases = null;
    this.testGenError = '';
  }

  copyTestCasesJson(): void {
    if (!this.generatedTestCases) return;
    navigator.clipboard.writeText(JSON.stringify(this.generatedTestCases, null, 2)).then(() => {
      this.testsCopied = true;
      setTimeout(() => (this.testsCopied = false), 2500);
    });
  }

  // ── Action: Root-Cause Analysis ─────────────────────────────────────────────
  onAnalyzeRootCause(): void {
    if (!this.testName.trim()) {
      this.rootCauseError = 'Please provide the failing test name or identifier.';
      return;
    }
    if (!this.failureLog.trim() || this.failureLog.trim().length < 10) {
      this.rootCauseError = 'Please provide error output or stack trace (at least 10 characters).';
      return;
    }

    this.rootCauseError = '';
    this.isAnalyzingRootCause = true;
    this.rootCauseResult = null;

    this.aiService
      .analyzeRootCause({
        test_name: this.testName.trim(),
        failure_log: this.failureLog.trim(),
        expected_behavior: this.expectedBehavior.trim() || undefined,
      })
      .subscribe({
        next: (res) => {
          this.rootCauseResult = res;
          this.isAnalyzingRootCause = false;
        },
        error: (err) => {
          this.isAnalyzingRootCause = false;
          this.rootCauseError =
            err.error?.detail || 'Failed to analyze root cause. Please verify API configuration.';
        },
      });
  }

  resetRootCause(): void {
    this.testName = '';
    this.failureLog = '';
    this.expectedBehavior = '';
    this.rootCauseResult = null;
    this.rootCauseError = '';
  }

  copyRootCauseSummary(): void {
    if (!this.rootCauseResult) return;
    const text = `Test: ${this.rootCauseResult.test_name}\nSummary: ${this.rootCauseResult.summary}\n\nProbable Causes:\n${this.rootCauseResult.probable_causes.map((c) => '- ' + c).join('\n')}\n\nSuggested Fixes:\n${this.rootCauseResult.suggested_fixes.map((f) => '- ' + f).join('\n')}`;
    navigator.clipboard.writeText(text).then(() => {
      this.rootCauseCopied = true;
      setTimeout(() => (this.rootCauseCopied = false), 2500);
    });
  }

  // ── Action: Bug Enhancement ─────────────────────────────────────────────────
  onEnhanceBug(): void {
    if (!this.bugTitle.trim() || this.bugTitle.trim().length < 5) {
      this.bugEnhanceError = 'Please provide a bug title of at least 5 characters.';
      return;
    }

    this.bugEnhanceError = '';
    this.isEnhancingBug = true;
    this.enhancedBugResult = null;

    this.aiService
      .enhanceBug({
        bug_title: this.bugTitle.trim(),
        raw_notes: this.rawNotes.trim() || undefined,
      })
      .subscribe({
        next: (res) => {
          this.enhancedBugResult = res;
          this.isEnhancingBug = false;
        },
        error: (err) => {
          this.isEnhancingBug = false;
          this.bugEnhanceError =
            err.error?.detail || 'Failed to enhance bug report. Please verify API configuration.';
        },
      });
  }

  resetBugEnhancer(): void {
    this.bugTitle = '';
    this.rawNotes = '';
    this.enhancedBugResult = null;
    this.bugEnhanceError = '';
  }

  copyEnhancedBug(): void {
    if (!this.enhancedBugResult) return;
    const ticket = `Title: ${this.enhancedBugResult.enhanced_title}\nSeverity: ${this.enhancedBugResult.suggested_severity.toUpperCase()}\n\nDescription:\n${this.enhancedBugResult.description}\n\nSteps to Reproduce:\n${this.enhancedBugResult.steps_to_reproduce.join('\n')}\n\nExpected Result: ${this.enhancedBugResult.expected_result}\nActual Result: ${this.enhancedBugResult.actual_result}`;
    navigator.clipboard.writeText(ticket).then(() => {
      this.bugCopied = true;
      setTimeout(() => (this.bugCopied = false), 2500);
    });
  }

  // Helpers
  getPriorityClass(priority: string): string {
    const p = (priority || '').toLowerCase();
    if (p === 'critical') return 'badge-critical';
    if (p === 'high') return 'badge-high';
    if (p === 'medium') return 'badge-medium';
    return 'badge-low';
  }
}
