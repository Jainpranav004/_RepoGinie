"use client";

/**
 * API service for RepoGPT backend
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface AnalyzeRequest {
  owner: string;
  repo: string;
  provider: string;
  api_key: string;
  embed_provider?: string;
  embed_api_key?: string;
  collection_name?: string;

}

export interface AnalyzeResponse {
  status: string;
  message: string;
  owner: string;
  repo: string;
  collection_name: string;
  chunks_indexed: number;
  snapshot_id: string;
}

export interface AnswerRequest {
  owner: string;
  repo: string;
  question: string;
  snapshot_id: string;
  provider: string;
  model: string;
  api_key: string;
  embed_provider?: string;
  embed_api_key?: string;
  collection_name?: string;
}

export interface AnswerResponse {
  answer: string;
  question: string;
  provider: string;
  model: string;
}

/**
 * Analyze a GitHub repository
 * Loads the repo, chunks it, and indexes it into Pinecone
 */
export async function analyzeRepository(
  request: AnalyzeRequest,
): Promise<AnalyzeResponse> {
  const response = await fetch(`${API_BASE_URL}/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      error.detail || `Failed to analyze repository: ${response.statusText}`,
    );
  }

  return response.json();
}

/**
 * Ask a question about an analyzed repository
 * Uses the RAG index to find relevant code and generate an answer
 */
export async function askQuestion(
  request: AnswerRequest,
): Promise<AnswerResponse> {
  const response = await fetch(`${API_BASE_URL}/answer`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const reasons: Record<number, string> = {
      400: "Check the embedding provider and its API key.",
      401: "Check provider credentials.",
      404: "Check the repository snapshot and embedding provider.",
      422: "Check the backend AnswerRequest fields.",
      429: "Provider rate limit reached. Wait before retrying.",
      500: "Check the backend terminal for the failing retrieval or generation step.",
    };
    throw new RequestError(`/answer HTTP ${response.status}. ${reasons[response.status] ?? "Check the backend terminal."}`);
  }

  return response.json();
}

export class RequestError extends Error {}

/**
 * Check if the backend is running
 */
export async function healthCheck(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`);
    return response.ok;
  } catch {
    return false;
  }
}
