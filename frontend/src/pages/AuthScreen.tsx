import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { LoginResponse, UserResponse } from '../types/api';
import { apiFetch } from '../lib/api';

export const AuthScreen: React.FC = () => {
  const [tab, setTab] = useState<'login' | 'register'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const navigate = useNavigate();

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Client-side validation: valid email & min 8 chars password
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(email.trim())) {
      setError('Please enter a valid email address.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }

    setLoading(true);
    try {
      const res = await apiFetch('/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name.trim(), email: email.trim(), password }),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || 'Registration failed');
      }

      const registeredUser: UserResponse = await res.json();

      // On success: auto-switch to Login tab with email pre-filled and password cleared
      setEmail(registeredUser.email);
      setPassword('');
      setName('');
      setTab('login');
    } catch (err: any) {
      setError(err.message || 'Registration failed. Please check your details.');
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      // Must send application/x-www-form-urlencoded (OAuth2 password flow: username & password)
      const params = new URLSearchParams();
      params.append('username', email.trim());
      params.append('password', password);

      const res = await apiFetch('/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: params.toString(),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || 'Incorrect email or password');
      }

      const data: LoginResponse = await res.json();

      // Store in localStorage for refresh persistence
      localStorage.setItem('auth_token', data.access_token);
      localStorage.setItem('user_id', data.user_id);
      localStorage.setItem('user_name', data.name);

      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0b0f0e] text-[#f0fdf4] p-4">
      <div className="w-full max-w-md bg-[#111815] border border-[#1e2c26] rounded-2xl p-8 shadow-2xl">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-[#18221e] border border-[#2a3d35] text-[#10b981] font-bold text-xl mb-3 shadow-[0_0_20px_rgba(16,185,129,0.15)]">
            AI
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[#f0fdf4]">Smart Interview Platform</h1>
          <p className="text-sm text-[#86a397] mt-1">Autonomous candidate assessment & feedback</p>
        </div>

        {/* Segmented Control / Tabs */}
        <div className="flex bg-[#0b0f0e] p-1 rounded-xl border border-[#1e2c26] mb-6">
          <button
            type="button"
            className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all cursor-pointer ${
              tab === 'login'
                ? 'bg-[#18221e] text-[#10b981] border border-[#2a3d35] shadow-sm'
                : 'text-[#86a397] hover:text-[#f0fdf4]'
            }`}
            onClick={() => {
              setTab('login');
              setError(null);
            }}
          >
            Log In
          </button>
          <button
            type="button"
            className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all cursor-pointer ${
              tab === 'register'
                ? 'bg-[#18221e] text-[#10b981] border border-[#2a3d35] shadow-sm'
                : 'text-[#86a397] hover:text-[#f0fdf4]'
            }`}
            onClick={() => {
              setTab('register');
              setError(null);
            }}
          >
            Register
          </button>
        </div>

        {/* Inline Error State */}
        {error && (
          <div className="mb-5 p-3 bg-[#2a1315] border border-[#5c2428] text-[#f87171] rounded-xl text-sm leading-relaxed">
            {error}
          </div>
        )}

        {tab === 'login' ? (
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#86a397] mb-1.5">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
                className="w-full px-3.5 py-2.5 bg-[#0b0f0e] border border-[#1e2c26] rounded-xl text-sm text-[#f0fdf4] placeholder-[#4e655c] focus:outline-none focus:border-[#10b981] focus:ring-1 focus:ring-[#10b981] transition-all"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#86a397] mb-1.5">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 bg-[#0b0f0e] border border-[#1e2c26] rounded-xl text-sm text-[#f0fdf4] placeholder-[#4e655c] focus:outline-none focus:border-[#10b981] focus:ring-1 focus:ring-[#10b981] transition-all"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 bg-[#10b981] hover:bg-[#059669] text-black font-semibold rounded-xl transition-all shadow-[0_0_15px_rgba(16,185,129,0.2)] disabled:opacity-50 cursor-pointer mt-2"
            >
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleRegister} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#86a397] mb-1.5">
                Full Name
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Alice Smith"
                className="w-full px-3.5 py-2.5 bg-[#0b0f0e] border border-[#1e2c26] rounded-xl text-sm text-[#f0fdf4] placeholder-[#4e655c] focus:outline-none focus:border-[#10b981] focus:ring-1 focus:ring-[#10b981] transition-all"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#86a397] mb-1.5">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
                className="w-full px-3.5 py-2.5 bg-[#0b0f0e] border border-[#1e2c26] rounded-xl text-sm text-[#f0fdf4] placeholder-[#4e655c] focus:outline-none focus:border-[#10b981] focus:ring-1 focus:ring-[#10b981] transition-all"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#86a397] mb-1.5">
                Password (min 8 characters)
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 bg-[#0b0f0e] border border-[#1e2c26] rounded-xl text-sm text-[#f0fdf4] placeholder-[#4e655c] focus:outline-none focus:border-[#10b981] focus:ring-1 focus:ring-[#10b981] transition-all"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 px-4 bg-[#10b981] hover:bg-[#059669] text-black font-semibold rounded-xl transition-all shadow-[0_0_15px_rgba(16,185,129,0.2)] disabled:opacity-50 cursor-pointer mt-2"
            >
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
