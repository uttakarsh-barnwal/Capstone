import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { InterviewResponse } from '../types/api';
import { apiFetch } from '../lib/api';

export const Dashboard: React.FC = () => {
  const [userName, setUserName] = useState<string>('Candidate');
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const token = localStorage.getItem('auth_token');
    const storedName = localStorage.getItem('user_name');

    if (!token) {
      navigate('/login');
      return;
    }

    if (storedName) {
      setUserName(storedName);
    }
  }, [navigate]);

  const handleStartInterview = async () => {
    setStarting(true);
    setError(null);
    try {
      const res = await apiFetch('/interviews/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({ resume_id: null }),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || 'Failed to initialize interview session');
      }

      const interview: InterviewResponse = await res.json();
      navigate(`/interview/${interview.id}`);
    } catch (err: any) {
      setError(err.message || 'Could not start interview session. Please try again.');
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0b0f0e] text-[#f0fdf4] flex flex-col items-center justify-center p-6">
      <div className="max-w-xl w-full bg-[#111815] border border-[#1e2c26] rounded-2xl p-10 text-center shadow-2xl">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#18221e] border border-[#2a3d35] text-xs font-semibold text-[#10b981] mb-6">
          <span className="w-2 h-2 rounded-full bg-[#10b981] animate-pulse"></span>
          Ready for Session
        </div>

        <h1 className="text-3xl font-bold tracking-tight text-[#f0fdf4] mb-3">
          Welcome back, <span className="text-[#10b981]">{userName}</span>
        </h1>
        <p className="text-sm text-[#86a397] mb-8 leading-relaxed max-w-md mx-auto">
          Start your automated technical & behavioral mock interview. Our multimodal engine evaluates your spoken response, technical accuracy, and pacing in real time.
        </p>

        {error && (
          <div className="mb-6 p-3.5 bg-[#2a1315] border border-[#5c2428] text-[#f87171] rounded-xl text-sm">
            {error}
          </div>
        )}

        <button
          onClick={handleStartInterview}
          disabled={starting}
          className="w-full py-4 px-6 bg-[#10b981] hover:bg-[#059669] text-black font-bold text-lg rounded-xl transition-all shadow-[0_0_25px_rgba(16,185,129,0.25)] hover:shadow-[0_0_35px_rgba(16,185,129,0.4)] disabled:opacity-50 cursor-pointer"
        >
          {starting ? 'Initializing Session...' : 'Start Interview'}
        </button>

        {/* Future Scope Placeholder: Interview History List */}
        {/* Placeholder: Historical interview sessions list will be wired here when GET /interviews endpoint is available */}
        <div className="mt-10 pt-6 border-t border-[#1e2c26] text-xs text-[#4e655c]">
          Smart Interview Platform • Multimodal Real-Time AI Evaluator
        </div>
      </div>
    </div>
  );
};
