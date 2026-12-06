import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import type { QuestionResponse, AnswerResponse, InterviewResponse } from '../types/api';
import { apiFetch } from '../lib/api';

export const InterviewFlow: React.FC = () => {
  const { interviewId } = useParams<{ interviewId: string }>();
  const navigate = useNavigate();

  const [questions, setQuestions] = useState<QuestionResponse[]>([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answerText, setAnswerText] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [lastFeedback, setLastFeedback] = useState<AnswerResponse | null>(null);
  const [finishedResult, setFinishedResult] = useState<InterviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!interviewId) return;

    const fetchQuestions = async () => {
      try {
        const res = await apiFetch(`/interviews/${interviewId}/questions`, {
          headers: {
            Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
          },
        });
        if (!res.ok) throw new Error('Failed to load interview questions');
        const data: QuestionResponse[] = await res.json();
        setQuestions(data);
      } catch (err: any) {
        setError(err.message || 'Error loading questions');
      } finally {
        setLoading(false);
      }
    };

    fetchQuestions();
  }, [interviewId]);

  const handleSubmitAnswer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answerText.trim() || !interviewId || questions.length === 0) return;

    setSubmitting(true);
    setError(null);
    const questionId = questions[currentIdx].id;

    try {
      const res = await apiFetch(
        `/interviews/${interviewId}/questions/${questionId}/answers`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
          },
          body: JSON.stringify({ answer_text: answerText }),
        }
      );

      if (!res.ok) throw new Error('Failed to submit answer');
      const data: AnswerResponse = await res.json();
      setLastFeedback(data);

      if (currentIdx + 1 < questions.length) {
        setCurrentIdx((prev) => prev + 1);
        setAnswerText('');
      } else {
        // All answered -> Finish Interview
        const finishRes = await apiFetch(`/interviews/${interviewId}/finish`, {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
          },
        });
        if (!finishRes.ok) throw new Error('Failed to finish interview');
        const finalData: InterviewResponse = await finishRes.json();
        setFinishedResult(finalData);
      }
    } catch (err: any) {
      setError(err.message || 'Error processing response');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0b0f0e] text-[#86a397] flex items-center justify-center">
        Loading interview questions...
      </div>
    );
  }

  if (finishedResult) {
    return (
      <div className="min-h-screen bg-[#0b0f0e] text-[#f0fdf4] flex flex-col items-center justify-center p-6">
        <div className="max-w-xl w-full bg-[#111815] border border-[#1e2c26] rounded-2xl p-8 text-center shadow-2xl">
          <div className="w-16 h-16 rounded-full bg-[#18221e] border border-[#2a3d35] flex items-center justify-center mx-auto mb-4 text-[#10b981] text-2xl font-bold">
            ✓
          </div>
          <h2 className="text-2xl font-bold text-[#f0fdf4] mb-2">Interview Completed!</h2>
          <p className="text-sm text-[#86a397] mb-6">
            Here are your performance metrics evaluated by the scoring models:
          </p>

          <div className="grid grid-cols-3 gap-4 mb-8">
            <div className="bg-[#18221e] border border-[#2a3d35] p-4 rounded-xl">
              <div className="text-xs text-[#86a397] uppercase">Overall</div>
              <div className="text-2xl font-bold text-[#10b981] mt-1">{finishedResult.overall_score}%</div>
            </div>
            <div className="bg-[#18221e] border border-[#2a3d35] p-4 rounded-xl">
              <div className="text-xs text-[#86a397] uppercase">Technical</div>
              <div className="text-2xl font-bold text-[#10b981] mt-1">{finishedResult.technical_score}%</div>
            </div>
            <div className="bg-[#18221e] border border-[#2a3d35] p-4 rounded-xl">
              <div className="text-xs text-[#86a397] uppercase">Communication</div>
              <div className="text-2xl font-bold text-[#10b981] mt-1">{finishedResult.communication_score}%</div>
            </div>
          </div>

          <button
            onClick={() => navigate('/dashboard')}
            className="w-full py-3 bg-[#10b981] hover:bg-[#059669] text-black font-semibold rounded-xl transition-all cursor-pointer"
          >
            Back to Dashboard
          </button>
        </div>
      </div>
    );
  }

  const currentQuestion = questions[currentIdx];

  return (
    <div className="min-h-screen bg-[#0b0f0e] text-[#f0fdf4] p-6 flex flex-col items-center justify-center">
      <div className="max-w-2xl w-full bg-[#111815] border border-[#1e2c26] rounded-2xl p-8 shadow-2xl">
        <div className="flex justify-between items-center mb-6">
          <span className="text-xs font-semibold uppercase px-2.5 py-1 rounded bg-[#18221e] border border-[#2a3d35] text-[#10b981]">
            Question {currentIdx + 1} of {questions.length} • {currentQuestion?.question_type}
          </span>
          <button
            onClick={() => navigate('/dashboard')}
            className="text-xs text-[#86a397] hover:text-[#f0fdf4] cursor-pointer"
          >
            Exit to Dashboard
          </button>
        </div>

        <h2 className="text-xl font-semibold mb-6 leading-relaxed text-[#f0fdf4]">
          {currentQuestion?.question_text}
        </h2>

        {error && (
          <div className="mb-4 p-3 bg-[#2a1315] border border-[#5c2428] text-[#f87171] rounded-xl text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmitAnswer} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-[#86a397] mb-2">
              Your Answer / Speech Transcript
            </label>
            <textarea
              rows={5}
              required
              value={answerText}
              onChange={(e) => setAnswerText(e.target.value)}
              placeholder="Type or speak your answer here..."
              className="w-full p-4 bg-[#0b0f0e] border border-[#1e2c26] rounded-xl text-sm text-[#f0fdf4] placeholder-[#4e655c] focus:outline-none focus:border-[#10b981] focus:ring-1 focus:ring-[#10b981]"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || !answerText.trim()}
            className="w-full py-3 px-4 bg-[#10b981] hover:bg-[#059669] text-black font-semibold rounded-xl transition-all disabled:opacity-50 cursor-pointer shadow-[0_0_15px_rgba(16,185,129,0.2)]"
          >
            {submitting
              ? 'Evaluating response...'
              : currentIdx + 1 < questions.length
              ? 'Submit & Next Question'
              : 'Submit & Complete Interview'}
          </button>
        </form>

        {lastFeedback && (
          <div className="mt-6 p-4 bg-[#18221e] border border-[#2a3d35] rounded-xl text-sm">
            <div className="text-xs font-semibold text-[#10b981] mb-1">Previous Answer Evaluation:</div>
            <p className="text-[#86a397]">{lastFeedback.feedback}</p>
          </div>
        )}
      </div>
    </div>
  );
};
