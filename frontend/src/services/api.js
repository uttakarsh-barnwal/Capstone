/**
 * api.js — Central API service for Nova AI frontend.
 * Communicates with FastAPI backend (/api/v1).
 */

const API_BASE = (typeof window !== "undefined" && (window.location.port === "5173" || window.location.port === "3000"))
  ? "http://localhost:8000/api/v1"
  : "/api/v1";

function getHeaders() {
  const headers = {};
  const groqKey = localStorage.getItem("nova_groq_api_key");
  if (groqKey && groqKey.trim()) {
    headers["X-Groq-Api-Key"] = groqKey.trim();
  }
  return headers;
}

export const api = {
  /** Check if backend is alive */
  async checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/health`, { method: "GET" });
      return res.ok;
    } catch {
      return false;
    }
  },

  /** Upload resume and get AI role analysis + generated questions */
  async prepareFromResume(file, jobRole = "Software Engineer", numQuestions = 5) {
    const formData = new FormData();
    formData.append("resume_file", file);
    formData.append("job_role", jobRole);
    formData.append("num_questions", numQuestions);

    const res = await fetch(`${API_BASE}/interviews/prepare-from-resume`, {
      method: "POST",
      headers: getHeaders(),
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Failed to analyze resume" }));
      throw new Error(err.detail || "Resume processing error");
    }
    return res.json();
  },

  /** Start a new interview session */
  async createInterview({ jobRole, candidateName, resumeAnalysis, questions }) {
    const res = await fetch(`${API_BASE}/interviews/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...getHeaders(),
      },
      body: JSON.stringify({
        job_role: jobRole,
        candidate_name: candidateName,
        resume_analysis: resumeAnalysis,
        questions: questions,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Failed to initialize interview" }));
      throw new Error(err.detail || "Interview initialization failed");
    }
    return res.json();
  },

  /** Fetch questions for an interview */
  async getQuestions(interviewId) {
    const res = await fetch(`${API_BASE}/interviews/${interviewId}/questions`, {
      headers: getHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch interview questions");
    return res.json();
  },

  /** Submit answer for AI scoring and follow-up generation */
  async submitAnswer(interviewId, questionId, answerText, multimodalSnapshot = null) {
    const res = await fetch(`${API_BASE}/interviews/${interviewId}/questions/${questionId}/answers`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...getHeaders(),
      },
      body: JSON.stringify({
        answer_text: answerText,
        multimodal_snapshot: multimodalSnapshot,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Failed to evaluate answer" }));
      throw new Error(err.detail || "Answer evaluation error");
    }
    return res.json();
  },

  /** Check backend optional AI/ML capabilities */
  async getCapabilities() {
    try {
      const res = await fetch(`${API_BASE}/interviews/capabilities`, {
        method: "GET",
        headers: getHeaders(),
      });
      if (!res.ok) return {};
      return await res.json();
    } catch {
      return {};
    }
  },

  /** Send a single webcam frame (JPEG/PNG Blob) for server-side CV analysis */
  async sendCvFrame(interviewId, blob, signal) {
    try {
      const formData = new FormData();
      formData.append("frame", blob, "frame.jpg");

      const res = await fetch(`${API_BASE}/interviews/${interviewId}/multimodal/frame`, {
        method: "POST",
        headers: getHeaders(),
        body: formData,
        signal,
      });
      const data = await res.json().catch(() => null);
      return { ok: res.ok, status: res.status, data };
    } catch {
      return { ok: false, status: 0, data: null };
    }
  },

  /** Submit recorded audio answer for Whisper transcription, delivery scoring, and AI evaluation */
  async submitAnswerAudio(interviewId, questionId, blob, mimeType = "audio/webm", timeoutMs = 30000) {
    try {
      const baseType = (mimeType || "audio/webm").split(";")[0].trim().toLowerCase();
      const extMap = {
        "audio/webm": "webm",
        "audio/wav": "wav",
        "audio/x-wav": "wav",
        "audio/wave": "wav",
        "audio/mpeg": "mp3",
        "audio/mp4": "m4a",
        "audio/x-m4a": "m4a",
      };
      const ext = extMap[baseType] || "webm";

      const formData = new FormData();
      formData.append("audio", blob, `answer.${ext}`);

      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
      try {
        const res = await fetch(
          `${API_BASE}/interviews/${interviewId}/questions/${questionId}/answers/audio`,
          {
            method: "POST",
            headers: getHeaders(),
            body: formData,
            signal: controller.signal,
          }
        );
        const data = await res.json().catch(() => null);
        return { ok: res.ok, status: res.status, data };
      } finally {
        clearTimeout(timeoutId);
      }
    } catch {
      return { ok: false, status: 0, data: null };
    }
  },

  /** Send computer vision face/eye telemetry */
  async sendMultimodalTelemetry(interviewId, telemetry) {
    try {
      const res = await fetch(`${API_BASE}/interviews/${interviewId}/multimodal`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(telemetry),
      });
      return res.ok;
    } catch {
      return false;
    }
  },

  /** Complete interview and compute final scores */
  async finishInterview(interviewId) {
    const res = await fetch(`${API_BASE}/interviews/${interviewId}/finish`, {
      method: "POST",
      headers: getHeaders(),
    });
    if (!res.ok) throw new Error("Failed to finish interview session");
    return res.json();
  },

  /** Get post-interview evaluation report */
  async getEvaluation(interviewId) {
    const res = await fetch(`${API_BASE}/evaluation/${interviewId}`, {
      headers: getHeaders(),
    });
    if (!res.ok) throw new Error("Failed to fetch evaluation report");
    return res.json();
  },

  /** Instant standalone answer evaluation for practice */
  async evaluateLive(questionText, questionCategory, candidateAnswer, jobRole) {
    const res = await fetch(`${API_BASE}/interviews/evaluate-live`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...getHeaders(),
      },
      body: JSON.stringify({
        question_text: questionText,
        question_category: questionCategory,
        candidate_answer: candidateAnswer,
        job_role: jobRole,
        generate_follow_up: true,
      }),
    });
    if (!res.ok) throw new Error("Live evaluation failed");
    return res.json();
  },

  /** List all interview sessions for recruiter dashboard */
  async listInterviews() {
    const res = await fetch(`${API_BASE}/interviews/`, {
      headers: getHeaders(),
    });
    if (!res.ok) throw new Error("Failed to list interview sessions");
    return res.json();
  },
};
