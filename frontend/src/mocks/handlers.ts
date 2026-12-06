import { http, HttpResponse } from 'msw';
import type {
  UserRegisterRequest,
  UserResponse,
  LoginResponse,
  InterviewCreate,
  InterviewResponse,
  QuestionResponse,
  AnswerCreate,
  AnswerResponse,
} from '../types/api';

// Realistic fixture user store
const mockUsers = [
  {
    id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Alice Smith',
    email: 'alice@example.com',
    password: 'Password123!',
    is_active: true,
    created_at: '2026-08-30T10:00:00Z',
    updated_at: '2026-08-30T10:00:00Z',
  },
];

// Token -> User ID mapping for authenticating requests in mocks
const mockTokenToUserId = new Map<string, string>();

// In-memory interviews store
const mockInterviews: Record<string, InterviewResponse> = {};

// Helper to extract user_id from Authorization header
function getUserIdFromAuthHeader(request: Request): string | null {
  const authHeader = request.headers.get('Authorization');
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return null;
  }
  const token = authHeader.replace('Bearer ', '').trim();
  return mockTokenToUserId.get(token) || null;
}

export const handlers = [
  // POST */auth/register
  http.post('*/auth/register', async ({ request }) => {
    const body = (await request.json()) as UserRegisterRequest;

    if (!body.name || !body.email || !body.password) {
      return HttpResponse.json(
        { detail: 'Invalid request body' },
        { status: 400 }
      );
    }

    const existingUser = mockUsers.find((u) => u.email.toLowerCase() === body.email.toLowerCase());
    if (existingUser) {
      return HttpResponse.json(
        { detail: 'A user with this email already exists' },
        { status: 400 }
      );
    }

    const now = new Date().toISOString();
    const newUserRecord = {
      id: crypto.randomUUID(),
      name: body.name.trim(),
      email: body.email.trim(),
      password: body.password,
      is_active: true,
      created_at: now,
      updated_at: now,
    };

    mockUsers.push(newUserRecord);

    const response: UserResponse = {
      id: newUserRecord.id,
      name: newUserRecord.name,
      email: newUserRecord.email,
      is_active: newUserRecord.is_active,
      created_at: newUserRecord.created_at,
      updated_at: newUserRecord.updated_at,
    };

    return HttpResponse.json(response, { status: 201 });
  }),

  // POST */auth/login (OAuth2 password flow: application/x-www-form-urlencoded)
  http.post('*/auth/login', async ({ request }) => {
    const formData = await request.formData();
    const username = formData.get('username') as string | null;
    const password = formData.get('password') as string | null;

    const user = mockUsers.find(
      (u) => u.email.toLowerCase() === username?.toLowerCase() && u.password === password
    );

    if (!user) {
      return HttpResponse.json(
        { detail: 'Incorrect email or password' },
        { status: 401 }
      );
    }

    const token = 'mock-jwt-token-' + crypto.randomUUID();
    mockTokenToUserId.set(token, user.id);

    const response: LoginResponse = {
      access_token: token,
      token_type: 'bearer',
      user_id: user.id,
      name: user.name,
    };

    return HttpResponse.json(response, { status: 200 });
  }),

  // POST */interviews/
  http.post('*/interviews/', async ({ request }) => {
    const userId = getUserIdFromAuthHeader(request);
    if (!userId) {
      return HttpResponse.json({ detail: 'Not authenticated' }, { status: 401 });
    }

    const body = (await request.json().catch(() => ({}))) as InterviewCreate;
    const interviewId = crypto.randomUUID();
    const now = new Date().toISOString();

    const newInterview: InterviewResponse = {
      id: interviewId,
      user_id: userId,
      resume_id: body.resume_id || null,
      status: 'in_progress',
      overall_score: null,
      technical_score: null,
      communication_score: null,
      created_at: now,
      updated_at: now,
    };

    mockInterviews[interviewId] = newInterview;
    return HttpResponse.json(newInterview, { status: 201 });
  }),

  // GET */interviews/:interview_id/questions
  http.get('*/interviews/:interview_id/questions', ({ params }) => {
    const { interview_id } = params as { interview_id: string };
    const now = new Date().toISOString();

    const questions: QuestionResponse[] = [
      {
        id: crypto.randomUUID(),
        interview_id: interview_id,
        question_text: 'Can you explain your experience with async programming and database transactions?',
        question_type: 'technical',
        created_at: now,
        updated_at: now,
      },
      {
        id: crypto.randomUUID(),
        interview_id: interview_id,
        question_text: 'Describe a situation where you had to debug a difficult performance issue.',
        question_type: 'technical',
        created_at: now,
        updated_at: now,
      },
      {
        id: crypto.randomUUID(),
        interview_id: interview_id,
        question_text: 'How do you handle disagreements within a team when designing software architecture?',
        question_type: 'behavioral',
        created_at: now,
        updated_at: now,
      },
    ];

    return HttpResponse.json(questions, { status: 200 });
  }),

  // POST */interviews/:interview_id/questions/:question_id/answers
  http.post(
    '*/interviews/:interview_id/questions/:question_id/answers',
    async ({ request, params }) => {
      const { question_id } = params as { question_id: string };
      const body = (await request.json()) as AnswerCreate;
      const now = new Date().toISOString();

      const response: AnswerResponse = {
        id: crypto.randomUUID(),
        question_id: question_id,
        answer_text: body.answer_text,
        audio_storage_path: null,
        grammar_score: 87.5,
        relevance_score: 91.0,
        feedback: 'Strong understanding of concepts demonstrated with clear, structured reasoning.',
        created_at: now,
        updated_at: now,
      };

      return HttpResponse.json(response, { status: 200 });
    }
  ),

  // POST */interviews/:interview_id/finish
  http.post('*/interviews/:interview_id/finish', ({ request, params }) => {
    const userId = getUserIdFromAuthHeader(request);
    const { interview_id } = params as { interview_id: string };

    const existing = mockInterviews[interview_id];
    if (!existing && !userId) {
      return HttpResponse.json({ detail: 'Not authenticated' }, { status: 401 });
    }

    const completedInterview: InterviewResponse = {
      id: interview_id,
      user_id: existing ? existing.user_id : (userId as string),
      resume_id: existing ? existing.resume_id : null,
      created_at: existing ? existing.created_at : new Date().toISOString(),
      status: 'completed',
      overall_score: 89.2,
      technical_score: 91.0,
      communication_score: 87.5,
      updated_at: new Date().toISOString(),
    };

    mockInterviews[interview_id] = completedInterview;
    return HttpResponse.json(completedInterview, { status: 200 });
  }),
];
