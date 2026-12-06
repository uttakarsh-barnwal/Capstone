import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthScreen } from './pages/AuthScreen';
import { Dashboard } from './pages/Dashboard';
import { InterviewFlow } from './pages/InterviewFlow';

export const App: React.FC = () => {
  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/login"
          element={
            localStorage.getItem('auth_token') ? (
              <Navigate to="/dashboard" replace />
            ) : (
              <AuthScreen />
            )
          }
        />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/interview/:interviewId" element={<InterviewFlow />} />
        <Route
          path="*"
          element={
            <Navigate
              to={localStorage.getItem('auth_token') ? '/dashboard' : '/login'}
              replace
            />
          }
        />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
