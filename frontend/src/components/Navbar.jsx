import React from 'react';
import { Settings, Crosshair, FileText, BarChart2, Flame, Users } from 'lucide-react';

export default function Navbar({ 
  activeTab, 
  setActiveTab, 
  backendStatus, 
  onOpenSettings, 
  onGoLanding, 
  onLaunchInterview 
}) {
  const navTabs = [
    { id: 'arena', label: 'ARENA', icon: Crosshair },
    { id: 'resume', label: 'RESUME INTEL', icon: FileText },
    { id: 'practice', label: 'PRACTICE LAB', icon: Flame },
    { id: 'recruiter', label: 'LEADERBOARD', icon: Users },
    { id: 'analytics', label: 'DEBRIEF', icon: BarChart2 },
  ];

  return (
    <nav className="w-full border-b-[2px] border-white/[0.15] bg-[#0a0a0b] flex flex-col md:flex-row items-stretch z-50 shrink-0 sticky top-0 select-none">
      {/* Brand & System Status - clicking goes to landing page */}
      <div 
        onClick={onGoLanding}
        title="Return to Nova AI Landing Page"
        className="flex-1 flex items-center justify-between md:justify-start px-6 md:px-8 py-4 md:py-5 md:border-r-[2px] border-white/[0.15] cursor-pointer hover:bg-white/[0.02] transition-colors group"
      >
        <span className="font-black text-white text-3xl md:text-4xl tracking-tighter uppercase group-hover:text-amber-400 transition-colors" style={{ letterSpacing: '-0.06em' }}>
          nova<span className="text-amber-500 group-hover:text-white">.</span>ai
        </span>

        <div className="flex items-center gap-2.5 ml-6 pl-6 border-l-[2px] border-white/10">
          <span 
            className={`w-2 h-2 rounded-full ${
              backendStatus 
                ? 'bg-amber-500 shadow-[0_0_10px_rgba(245,158,11,0.8)]' 
                : 'bg-red-500 shadow-[0_0_10px_rgba(239,68,68,0.8)]'
            } animate-pulse`} 
          />
          <span className="font-mono text-[11px] font-bold text-white/50 tracking-widest uppercase">
            {backendStatus ? 'RUNTIME.ACTIVE' : 'RUNTIME.OFFLINE'}
          </span>
        </div>
      </div>
      
      {/* Navigation tabs */}
      <div className="flex items-stretch overflow-x-auto no-scrollbar">
        {navTabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button 
              key={tab.id} 
              onClick={() => setActiveTab(tab.id)}
              className={`px-6 md:px-8 py-4 md:py-5 border-r-[2px] border-white/[0.15] font-mono text-[12px] md:text-[13px] font-bold uppercase tracking-widest whitespace-nowrap transition-colors duration-150 flex items-center gap-2 cursor-pointer ${
                isActive 
                  ? 'bg-amber-500 text-black font-black' 
                  : 'text-white/40 hover:text-black hover:bg-white'
              }`}
            >
              <tab.icon size={14} strokeWidth={isActive ? 3 : 2} />
              {tab.label}
            </button>
          );
        })}

        {/* Settings button */}
        <button
          onClick={onOpenSettings}
          title="Configure System Telemetry"
          className="px-6 py-4 md:py-5 border-r-[2px] border-white/[0.15] font-mono text-[13px] font-bold text-white/40 hover:text-black hover:bg-white transition-colors duration-150 uppercase tracking-widest whitespace-nowrap flex items-center gap-2 cursor-pointer"
        >
          <Settings size={14} strokeWidth={2.5} />
          CONFIG
        </button>

        {/* Quick Launch CTA - Launches active interview immediately */}
        <button 
          onClick={onLaunchInterview}
          title="Start Live Interview Session"
          className="flex items-center gap-2 px-8 py-4 md:py-5 bg-white text-black font-black font-mono text-[12px] md:text-[13px] hover:bg-amber-400 transition-colors duration-150 uppercase tracking-widest whitespace-nowrap cursor-pointer shadow-[0_0_15px_rgba(255,255,255,0.1)] active:scale-95"
        >
          LAUNCH INTERVIEW
        </button>
      </div>
    </nav>
  );
}
