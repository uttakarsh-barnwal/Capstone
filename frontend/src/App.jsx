import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import ResumeAnalyzer from './components/ResumeAnalyzer';
import InterviewArena from './components/InterviewArena';
import EvaluationDashboard from './components/EvaluationDashboard';
import PracticeLab from './components/PracticeLab';
import RecruiterPortal from './components/RecruiterPortal';
import SettingsModal from './components/SettingsModal';
import Background2DGrid from './components/Background2DGrid';
import { api } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('arena');
  const [inActiveSession, setInActiveSession] = useState(false);
  const [showLaunchModal, setShowLaunchModal] = useState(false);
  const [backendStatus, setBackendStatus] = useState(false);
  const [interviewConfig, setInterviewConfig] = useState(null);
  const [completedInterviewData, setCompletedInterviewData] = useState(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  useEffect(() => {
    let mounted = true;
    async function check() {
      const isAlive = await api.checkHealth();
      if (mounted) setBackendStatus(isAlive);
    }
    check();
    const timer = setInterval(check, 8000);
    return () => { 
      mounted = false; 
      clearInterval(timer); 
    };
  }, []);

  const handleGoLanding = () => {
    setActiveTab('arena');
    setInActiveSession(false);
    setShowLaunchModal(false);
    setInterviewConfig(null);
  };

  const handleLaunchInterview = (config = null) => {
    if (config) {
      setInterviewConfig(config);
    }
    setActiveTab('arena');
    setShowLaunchModal(true);
  };

  const handleFinishInterview = (report) => {
    setCompletedInterviewData(report);
    setInActiveSession(false);
    setShowLaunchModal(false);
    setActiveTab('analytics');
  };

  const handleInspectCandidate = (candidate) => {
    setCompletedInterviewData(candidate);
    setActiveTab('analytics');
  };

  const handleResetInterview = () => {
    setInterviewConfig(null);
    setCompletedInterviewData(null);
    setInActiveSession(false);
    setShowLaunchModal(false);
    setActiveTab('arena');
  };


  return (
    <div className="min-h-screen flex flex-col bg-[#0a0a0b] text-[#ededef] selection:bg-amber-500/30 selection:text-white relative overflow-hidden">
      
      {/* Interactive 2D Cybernetic Grid Background (algotrace DNA) */}
      <Background2DGrid />

      {/* Main App Content on Top of Grid */}
      <div className="relative z-10 flex flex-col flex-1">
        
        {/* Navigation Bar */}
        <Navbar
          activeTab={activeTab}
          setActiveTab={(tab) => {
            setActiveTab(tab);
            if (tab !== 'arena') {
              setInActiveSession(false);
            }
          }}
          backendStatus={backendStatus}
          onOpenSettings={() => setIsSettingsOpen(true)}
          onGoLanding={handleGoLanding}
          onLaunchInterview={() => handleLaunchInterview()}
        />

        {/* Dynamic Route Pages */}
        <main className="flex-1 w-full flex flex-col">
          {activeTab === 'arena' && (
            <InterviewArena
              key={interviewConfig?.jobRole || 'default-arena'}
              interviewConfig={interviewConfig}
              inActiveSession={inActiveSession}
              setInActiveSession={setInActiveSession}
              showLaunchModal={showLaunchModal}
              setShowLaunchModal={setShowLaunchModal}
              onFinishInterview={handleFinishInterview}
            />
          )}


          {activeTab === 'resume' && (
            <ResumeAnalyzer onLaunchInterview={handleLaunchInterview} />
          )}

          {activeTab === 'practice' && (
            <PracticeLab />
          )}

          {activeTab === 'recruiter' && (
            <RecruiterPortal onInspectCandidate={handleInspectCandidate} />
          )}

          {activeTab === 'analytics' && (
            <EvaluationDashboard
              interviewData={completedInterviewData}
              onReset={handleResetInterview}
            />
          )}
        </main>

        {/* Global Settings Modal */}
        <SettingsModal 
          isOpen={isSettingsOpen} 
          onClose={() => setIsSettingsOpen(false)} 
        />

        {/* Neo-Brutalist Technical Footer */}
        <footer className="mt-auto border-t-[2px] border-white/15 bg-[#0a0a0b]">
          <div className="max-w-[1600px] mx-auto px-8 py-6 flex flex-col md:flex-row items-center justify-between gap-4">
            <span className="text-white/30 text-[11px] font-mono uppercase tracking-wider">
              nova.ai © {new Date().getFullYear()} // MULTIMODAL INTERVIEW INTELLIGENCE CAPSTONE
            </span>
            <div className="flex items-center gap-6 flex-wrap">
              {[
                ['FASTAPI', 'PORT : 8000'],
                ['REACT 19', 'PORT : 5173'],
                ['PROSODICS', 'REAL-TIME WEBAUDIO'],
                ['VISION_MESH', 'LIVE CANVAS TRACKER'],
              ].map(([name, status]) => (
                <div key={name} className="flex items-center gap-2">
                  <span className="font-mono text-[11px] text-amber-500 font-bold">{name}</span>
                  <span className="font-mono text-[10px] text-white/30 uppercase">{status}</span>
                </div>
              ))}
            </div>
          </div>
        </footer>

      </div>

    </div>
  );
}
