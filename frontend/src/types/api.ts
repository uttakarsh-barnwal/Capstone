export interface UserRegisterRequest {
  name: string;
  email: string;
  password: string;
}

export interface UserResponse {
  id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  name: string;
}

export interface InterviewCreate {
  resume_id?: string | null;
}

export interface InterviewResponse {
  id: string;
  user_id: string;
  resume_id: string | null;
  status: string;
  overall_score: number | null;
  technical_score: number | null;
  communication_score: number | null;
  created_at: string;
  updated_at: string;
}

export interface QuestionResponse {
  id: string;
  interview_id: string;
  question_text: string;
  question_type: string;
  created_at: string;
  updated_at: string;
}

export interface AnswerCreate {
  answer_text: string;
}

export interface AnswerResponse {
  id: string;
  question_id: string;
  answer_text: string;
  audio_storage_path: string | null;
  grammar_score: number | null;
  relevance_score: number | null;
  feedback: string | null;
  created_at: string;
  updated_at: string;
}
