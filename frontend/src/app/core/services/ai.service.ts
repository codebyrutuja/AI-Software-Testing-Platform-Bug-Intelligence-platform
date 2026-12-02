import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface GeneratedTestStep {
  step_number: number;
  action: string;
  expected_result: string;
}

export interface GeneratedTestCase {
  title: string;
  description: string;
  test_type: string;
  priority: string;
  preconditions?: string | null;
  steps: GeneratedTestStep[];
}

export interface GenerateTestCasesRequest {
  requirement_text: string;
  count?: number;
}

export interface GenerateTestCasesResponse {
  test_cases: GeneratedTestCase[];
  count: number;
  model_used: string;
}

export interface AnalyzeRootCauseRequest {
  test_name: string;
  failure_log: string;
  expected_behavior?: string;
}

export interface AnalyzeRootCauseResponse {
  test_name: string;
  summary: string;
  probable_causes: string[];
  suggested_fixes: string[];
  prevention_tips: string[];
  model_used: string;
}

export interface EnhanceBugRequest {
  bug_title: string;
  raw_notes?: string;
}

export interface EnhanceBugResponse {
  enhanced_title: string;
  description: string;
  steps_to_reproduce: string[];
  expected_result: string;
  actual_result: string;
  suggested_severity: string;
  model_used: string;
}

@Injectable({ providedIn: 'root' })
export class AiService {
  private readonly base = `${environment.apiUrl}/ai`;

  constructor(private http: HttpClient) {}

  generateTestCases(payload: GenerateTestCasesRequest): Observable<GenerateTestCasesResponse> {
    return this.http.post<GenerateTestCasesResponse>(`${this.base}/generate-test-cases`, payload);
  }

  analyzeRootCause(payload: AnalyzeRootCauseRequest): Observable<AnalyzeRootCauseResponse> {
    return this.http.post<AnalyzeRootCauseResponse>(`${this.base}/analyze-root-cause`, payload);
  }

  enhanceBug(payload: EnhanceBugRequest): Observable<EnhanceBugResponse> {
    return this.http.post<EnhanceBugResponse>(`${this.base}/enhance-bug`, payload);
  }
}
