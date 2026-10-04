import React, { useState, useEffect } from 'react';
import { Activity, Eye, Mic, Terminal, Zap, CheckCircle2 } from 'lucide-react';

const REASONING_STEPS = [
  { stage: 'PROSODIC_ANALYSIS', detail: 'Audio frequency 142Hz · Pacing 138 WPM · Zero jitter', status: 'OPTIMAL' },
  { stage: 'FACIAL_LANDMARKS', detail: '468 mesh points locked · Direct eye gaze 94.2%', status: 'LOCKED' },
  { stage: 'SEMANTIC_PARSING', detail: 'Extracted: "connection pooling", "asyncpg", "Redis"', status: 'VERIFIED' },
  { stage: 'SIBLING_SYNTHESIS', detail: 'Generating follow-up: CAP theorem partition resilience', status: 'SYNTHESIZING' },
];

export default function HeroSimulation() {
  const [stepIdx, setStepIdx] = useState(0);
  const [gazeVal, setGazeVal] = useState(94);
  const [waveAmplitudes, setWaveAmplitudes] = useState([30, 60, 45, 80, 65, 40, 90, 55, 70, 35, 85, 50]);

  useEffect(() => {
    const timer = setInterval(() => {
      setStepIdx(prev => (prev + 1) % REASONING_STEPS.length);
      setGazeVal(prev => Math.min(98, Math.max(88, prev + Math.floor((Math.random() - 0.45) * 4))));
      setWaveAmplitudes(prev => prev.map(() => Math.floor(Math.random() * 70) + 20));
    }, 2400);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="w-full h-full border-[2px] border-white/20 bg-[#050505] flex flex-col justify-between overflow-hidden relative select-none">
      {/* Top Terminal Bar */}
      <div className="flex items-center justify-between px-5 h-12 border-b-[2px] border-white/20 bg-[#0a0a0b] shrink-0">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-amber-500 animate-pulse" />
          <span className="font-mono text-[11px] font-bold text-white/70 uppercase tracking-widest">
            RUNTIME.MULTIMODAL_STREAM
          </span>
        </div>
        <div className="flex items-center gap-3">
          <span className="font-mono text-[10px] text-white/40 uppercase tracking-wider">LATENCY: 38MS</span>
          <span className="font-mono text-[10px] px-2 py-0.5 border border-amber-500/40 text-amber-500 bg-amber-500/10 uppercase font-bold">
            PROD
          </span>
        </div>
      </div>

      {/* Middle Body: Multimodal Telemetry Grid */}
      <div className="p-6 flex-1 flex flex-col justify-between gap-6">
        
        {/* Upper: Live Waveform & Gaze Gauge */}
        <div className="grid grid-cols-2 gap-4">
          {/* Audio Prosody Waveform */}
          <div className="border-[2px] border-white/10 bg-[#0a0a0b] p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between mb-3">
              <span className="font-mono text-[11px] text-white/40 uppercase tracking-wider flex items-center gap-1.5">
                <Mic size={12} className="text-amber-500" /> PROSODICS
              </span>
              <span className="font-mono text-[10px] text-amber-500 font-bold">138 WPM</span>
            </div>
            {/* Waveform bars */}
            <div className="flex items-end justify-between h-14 gap-1 px-1">
              {waveAmplitudes.map((h, i) => (
                <div
                  key={i}
                  className="flex-1 bg-amber-500 transition-all duration-300"
                  style={{ height: `${h}%`, opacity: 0.4 + (h / 150) }}
                />
              ))}
            </div>
            <div className="mt-2 font-mono text-[9px] text-white/30 tracking-widest uppercase">
              TEMPO: NATURAL SPEECH
            </div>
          </div>

          {/* Vision Face & Gaze Tracking */}
          <div className="border-[2px] border-white/10 bg-[#0a0a0b] p-4 flex flex-col justify-between relative overflow-hidden">
            <div className="flex items-center justify-between mb-3">
              <span className="font-mono text-[11px] text-white/40 uppercase tracking-wider flex items-center gap-1.5">
                <Eye size={12} className="text-amber-500" /> VISION_GAZE
              </span>
              <span className="font-mono text-[10px] text-emerald-400 font-bold">{gazeVal}%</span>
            </div>

            {/* Target Reticle visual */}
            <div className="h-14 border border-dashed border-white/20 flex items-center justify-center relative">
              <div className="w-8 h-8 border border-amber-500/80 rounded-full flex items-center justify-center animate-ping opacity-30" />
              <div className="w-4 h-4 border-2 border-amber-500 flex items-center justify-center">
                <div className="w-1 h-1 bg-amber-500" />
              </div>
              <span className="absolute bottom-1 right-2 font-mono text-[9px] text-white/30">
                PITCH: +1.2°
              </span>
            </div>

            <div className="mt-2 font-mono text-[9px] text-white/30 tracking-widest uppercase">
              CONFIDENCE: HIGH (0.97)
            </div>
          </div>
        </div>

        {/* Lower: Simulated Candidate Reasoning & Pipeline */}
        <div className="border-[2px] border-white/10 bg-[#0a0a0b] p-4 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] text-white/50 uppercase tracking-widest flex items-center gap-1.5">
              <Terminal size={12} className="text-amber-500" /> LIVE_EXECUTION_LOGS
            </span>
            <span className="font-mono text-[10px] text-white/30 uppercase">STEP 0{stepIdx + 1} / 04</span>
          </div>

          <div className="space-y-2 font-mono text-[11px]">
            {REASONING_STEPS.map((step, idx) => {
              const isActive = idx === stepIdx;
              const isPast = idx < stepIdx;
              return (
                <div
                  key={step.stage}
                  className={`flex items-center justify-between p-2 border transition-colors ${
                    isActive 
                      ? 'border-amber-500/60 bg-amber-500/10 text-white' 
                      : isPast
                        ? 'border-white/5 text-white/40'
                        : 'border-transparent text-white/20'
                  }`}
                >
                  <div className="flex items-center gap-2 truncate">
                    <span className={isActive ? 'text-amber-500 font-bold' : 'text-white/20'}>
                      {isActive ? '>' : isPast ? '✓' : '·'}
                    </span>
                    <span className="font-bold tracking-wider">{step.stage}:</span>
                    <span className="truncate text-white/60">{step.detail}</span>
                  </div>
                  <span className={`text-[10px] px-2 py-0.5 border ${
                    isActive ? 'border-amber-500 text-amber-500' : 'border-white/10 text-white/30'
                  }`}>
                    {step.status}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

      </div>

      {/* Bottom Status Ticker */}
      <div className="h-10 border-t-[2px] border-white/20 bg-[#0a0a0b] px-5 flex items-center justify-between font-mono text-[11px] text-white/40">
        <span className="uppercase tracking-widest text-amber-500 font-bold flex items-center gap-1.5">
          <Zap size={12} /> OPENCV + GROQ ADAPTIVE SIBLING PIPELINE
        </span>
        <span className="hidden sm:inline uppercase tracking-wider text-white/30">
          60 FPS · 1080P PROCTOR
        </span>
      </div>
    </div>
  );
}
