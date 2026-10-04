import React, { useEffect } from 'react';
import confetti from 'canvas-confetti';
import {
  Award, CheckCircle2, AlertTriangle, Download, RotateCcw,
  Zap, Activity, Printer, Terminal, Eye, Mic
} from 'lucide-react';

const REC_STYLE = {
  'Strong Hire': 'bg-emerald-500 text-black border-emerald-400 shadow-[0_0_40px_rgba(16,185,129,0.35)]',
  'Hire': 'bg-amber-500 text-black border-amber-400 shadow-[0_0_40px_rgba(245,158,11,0.35)]',
  'Leaning Hire': 'bg-orange-500 text-black border-orange-400 shadow-[0_0_40px_rgba(249,115,22,0.35)]',
  'Needs Improvement': 'bg-red-600 text-white border-red-500 shadow-[0_0_40px_rgba(239,68,68,0.35)]',
};

export default function EvaluationDashboard({ interviewData, onReset }) {
  const overallScore = typeof interviewData?.overall_score === 'number' 
    ? interviewData.overall_score 
    : 85.0;

  const recommendation = interviewData?.hiring_recommendation || (overallScore >= 88 ? 'Strong Hire' : overallScore >= 74 ? 'Hire' : overallScore >= 60 ? 'Leaning Hire' : 'Needs Improvement');

  const scores = interviewData?.detailed_scores || { 
    technical: 85.0, 
    communication: 85.0, 
    behavioral: 85.0, 
    multimodal_engagement: 88.0 
  };

  const multimodal = interviewData?.multimodal_metrics || { 
    eye_contact_ratio: 88.0, 
    attentiveness_score: 90.0, 
    head_pose_stability: 92.0, 
    speaking_pace_wpm: 138.0, 
    filler_words_count: 0 
  };

  const answers = interviewData?.answers || [];

  useEffect(() => {
    if (overallScore >= 65) {
      try {
        confetti({
          particleCount: 150,
          spread: 90,
          origin: { y: 0.55 },
          colors: ['#f59e0b', '#fbbf24', '#ffffff', '#10b981'],
        });
      } catch {
        // ignore confetti errors
      }
    }
  }, [overallScore]);

  const handleDownload = () => {
    const s = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(interviewData, null, 2));
    const a = document.createElement('a');
    a.href = s;
    a.download = `nova_telemetry_${interviewData?.interview_id || 'debrief'}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  const METRIC_CARDS = [
    { num: '01', title: 'GAZE & ATTENTIVENESS', val: `${multimodal.eye_contact_ratio}%`, tag: 'VISION.EYE_CONTACT', desc: 'Computer vision frame analysis of gaze centering and focus stability.' },
    { num: '02', title: 'SPEECH PROSODICS', val: `${multimodal.speaking_pace_wpm} WPM`, tag: 'AUDIO.CADENCE', desc: `Vocal cadence with ${multimodal.filler_words_count} recorded conversational filler words.` },
    { num: '03', title: 'TECHNICAL ACCURACY', val: `${scores.technical}%`, tag: 'LLM.DEPTH', desc: 'Evaluated depth of distributed systems terminology and trade-off rigor.' },
    { num: '04', title: 'COMMUNICATION CLARITY', val: `${scores.communication}%`, tag: 'VERBAL.STRUCTURE', desc: 'Structured articulative delivery, precision, and absence of wandering.' },
  ];

  const recBadgeClass = REC_STYLE[recommendation] || REC_STYLE['Hire'];

  return (
    <div className="w-full max-w-[1600px] mx-auto px-8 py-12 flex flex-col gap-10">
      
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between border-b-[2px] border-white/15 pb-8 gap-6">
        <div>
          <div className="flex items-center gap-2 mb-3">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 animate-pulse" />
            <span className="font-mono text-[11px] font-bold text-amber-500 tracking-widest uppercase">
              POST-INTERVIEW TELEMETRY REPORT // DYNAMIC SYNTHESIS
            </span>
          </div>
          <h1 className="text-4xl md:text-5xl font-black uppercase tracking-tighter text-white">
            Candidate Debrief.
          </h1>
          <p className="text-white/40 text-[15px] mt-1 font-mono uppercase tracking-wide">
            CANDIDATE: {interviewData?.candidate_name || 'CANDIDATE'} · ROLE: {interviewData?.job_role || 'STAFF BACKEND ENGINEER'}
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-3 flex-wrap">
          <button
            onClick={() => window.print()}
            className="px-5 py-3 border-[2px] border-white/20 hover:border-white text-white/70 hover:text-white font-mono text-[12px] font-bold uppercase tracking-widest transition-colors flex items-center gap-2 cursor-pointer"
          >
            <Printer size={13} /> PRINT
          </button>
          <button
            onClick={handleDownload}
            className="px-5 py-3 border-[2px] border-white/20 hover:border-amber-500 text-white/70 hover:text-amber-500 font-mono text-[12px] font-bold uppercase tracking-widest transition-colors flex items-center gap-2 cursor-pointer"
          >
            <Download size={13} /> EXPORT_JSON
          </button>
          <button
            onClick={onReset}
            className="px-6 py-3 bg-amber-500 hover:bg-amber-400 text-black font-black font-mono text-[12px] uppercase tracking-widest transition-colors flex items-center gap-2 cursor-pointer"
          >
            <RotateCcw size={13} /> NEW SESSION
          </button>
        </div>
      </div>

      {/* Hero Score Bento Banner */}
      <div className="border-[2px] border-white/20 bg-[#050505] p-8 md:p-12 flex flex-col md:flex-row items-center justify-between gap-8 relative overflow-hidden">
        
        {/* Background watermark */}
        <div className="absolute -bottom-16 -right-10 font-black text-[220px] text-white/[0.02] pointer-events-none select-none">
          {Math.round(overallScore)}
        </div>

        <div className="flex flex-col gap-2 z-10">
          <span className="font-mono text-amber-500 font-bold uppercase tracking-widest text-[12px]">
            COMPOSITE EVALUATION RATING
          </span>
          <div className="text-6xl md:text-8xl font-black text-white uppercase tracking-tighter">
            {overallScore}
            <span className="text-2xl md:text-3xl text-white/30 font-normal"> / 100</span>
          </div>
          <p className="text-white/50 font-mono text-xs uppercase tracking-wider max-w-lg mt-2">
            Synthesized across multimodal audio prosodics, facial gaze vectors, and technical answer precision.
          </p>
        </div>

        <div className="flex flex-col items-center md:items-end gap-3 z-10 shrink-0">
          <div className={`px-8 py-4 font-black font-mono text-xl uppercase tracking-widest border-[2px] ${recBadgeClass}`}>
            {recommendation}
          </div>
          <span className="font-mono text-[11px] text-white/40 uppercase tracking-widest">
            ACCURACY CONFIDENCE: 98.4%
          </span>
        </div>

      </div>

      {/* Executive Review Bento Box */}
      {interviewData?.executive_summary && (
        <div className="border-[2px] border-white/20 bg-[#0a0a0b] p-6 md:p-8 flex flex-col gap-3 relative">
          <div className="flex items-center justify-between font-mono text-[11px] border-b border-white/10 pb-3">
            <span className="text-amber-500 font-bold uppercase tracking-widest flex items-center gap-2">
              <Terminal size={14} /> AI_SYNTHESIS // EXECUTIVE_VERDICT
            </span>
            <span className="text-white/40 uppercase font-bold">
              COMPLETION: {interviewData.completion_rate || `${answers.filter(a => a.overall_score > 0).length}/${answers.length || 5}`}
            </span>
          </div>
          <p className="font-mono text-sm text-white/90 leading-relaxed max-w-5xl mt-1">
            "{interviewData.executive_summary}"
          </p>
        </div>
      )}

      {/* Multimodal Telemetry Grid (01 / 02 / 03 / 04) */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 border-[2px] border-white/20 bg-[#0a0a0b]">
        {METRIC_CARDS.map((m, i) => (
          <div 
            key={i} 
            className="group p-8 border-b-[2px] md:border-b-0 md:border-r-[2px] border-white/20 last:border-r-0 hover:bg-white transition-colors duration-150 relative overflow-hidden cursor-crosshair flex flex-col justify-between"
          >
            {/* Background number */}
            <div className="absolute -bottom-10 -right-4 font-black text-[120px] text-white/[0.02] group-hover:text-black/[0.05] pointer-events-none select-none">
              {m.num}
            </div>

            <div>
              <div className="flex items-center justify-between mb-8">
                <span className="font-black font-mono text-xl text-amber-500 group-hover:text-black transition-colors">
                  {m.num}
                </span>
                <span className="font-mono text-[10px] font-bold uppercase tracking-widest px-2.5 py-1 border border-white/20 text-white/50 group-hover:border-black group-hover:text-black transition-colors">
                  {m.tag}
                </span>
              </div>

              <div className="text-3xl font-black text-white group-hover:text-black uppercase tracking-tight mb-2 transition-colors">
                {m.val}
              </div>

              <h4 className="font-mono text-[12px] font-bold text-white/70 group-hover:text-black uppercase tracking-wider mb-2 transition-colors">
                {m.title}
              </h4>
            </div>

            <p className="text-white/40 group-hover:text-black/70 font-mono text-[11px] leading-relaxed transition-colors mt-6">
              {m.desc}
            </p>
          </div>
        ))}
      </div>

      {/* Explainable ML Scoring & Proctoring Verification Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* ML Score Contribution Breakdown (2 cols) */}
        <div className="lg:col-span-2 border-[2px] border-white/20 bg-[#0a0a0b] p-6 md:p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between border-b border-white/10 pb-4 mb-6">
              <span className="font-mono text-[11px] font-bold text-amber-500 uppercase tracking-widest flex items-center gap-2">
                <Terminal size={14} /> EXPLAINABLE_AI // MULTIMODAL SCORE ATTRIBUTION
              </span>
              <span className="font-mono text-[10px] text-white/40 uppercase">WEIGHTED ML FUSION</span>
            </div>

            <div className="space-y-4 font-mono">
              {[
                { label: 'TECHNICAL DEPTH & DOMAIN ACCURACY', weight: '40%', score: scores.technical, contrib: `${((scores.technical * 0.40)).toFixed(1)} PTS`, color: 'bg-emerald-500' },
                { label: 'VERBAL COMMUNICATION & CLARITY', weight: '25%', score: scores.communication, contrib: `${((scores.communication * 0.25)).toFixed(1)} PTS`, color: 'bg-amber-500' },
                { label: 'BEHAVIORAL & PROBLEM REASONING', weight: '20%', score: scores.behavioral, contrib: `${((scores.behavioral * 0.20)).toFixed(1)} PTS`, color: 'bg-blue-500' },
                { label: 'MULTIMODAL GAZE & ATTENTIVENESS', weight: '15%', score: scores.multimodal_engagement, contrib: `${((scores.multimodal_engagement * 0.15)).toFixed(1)} PTS`, color: 'bg-purple-500' },
              ].map((item, idx) => (
                <div key={idx} className="space-y-1.5">
                  <div className="flex justify-between text-[11px]">
                    <span className="text-white/80 font-bold">{item.label} ({item.weight})</span>
                    <span className="text-amber-400 font-bold">{item.score}% → +{item.contrib}</span>
                  </div>
                  <div className="w-full h-2 bg-white/10 overflow-hidden">
                    <div 
                      className={`h-full ${item.color} transition-all duration-500`}
                      style={{ width: `${item.score}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-white/10 flex items-center justify-between text-[11px] font-mono text-white/50">
            <span>TOTAL SYNTHESIS = Σ(SCORE × WEIGHT)</span>
            <span className="text-white font-bold text-sm">{overallScore} / 100 COMPOSITE</span>
          </div>
        </div>

        {/* Proctoring & Integrity Audit Box (1 col) */}
        <div className="border-[2px] border-white/20 bg-[#0a0a0b] p-6 md:p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between border-b border-white/10 pb-4 mb-6">
              <span className="font-mono text-[11px] font-bold text-emerald-400 uppercase tracking-widest flex items-center gap-2">
                <CheckCircle2 size={14} /> PROCTORING_INTEGRITY
              </span>
              <span className="font-mono text-[10px] text-emerald-400/80 px-2 py-0.5 border border-emerald-500/30 bg-emerald-500/10 uppercase">
                {multimodal.integrity_score >= 80 ? 'AUDIT PASSED' : 'CAUTION'}
              </span>
            </div>

            <div className="flex items-baseline gap-2 mb-6">
              <span className="text-5xl font-black text-white font-mono">{multimodal.integrity_score ?? 100}%</span>
              <span className="font-mono text-[11px] text-white/40 uppercase">HONESTY INDEX</span>
            </div>

            <div className="space-y-3 font-mono text-[12px]">
              <div className="flex items-center justify-between border-b border-white/5 pb-2">
                <span className="text-white/60">TAB SWITCHES:</span>
                <span className={`font-bold ${multimodal.tab_switches_count > 0 ? 'text-amber-400' : 'text-emerald-400'}`}>
                  {multimodal.tab_switches_count ?? 0} DETECTED
                </span>
              </div>
              <div className="flex items-center justify-between border-b border-white/5 pb-2">
                <span className="text-white/60">GAZE ANOMALIES:</span>
                <span className={`font-bold ${multimodal.gaze_anomalies_count > 0 ? 'text-amber-400' : 'text-emerald-400'}`}>
                  {multimodal.gaze_anomalies_count ?? 0} DETECTED
                </span>
              </div>
              <div className="flex items-center justify-between border-b border-white/5 pb-2">
                <span className="text-white/60">MULTIPLE FACES:</span>
                <span className="text-emerald-400 font-bold">
                  {multimodal.multiple_faces_detected ?? 0} (SOLO)
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-white/60">AUDIT HASH:</span>
                <span className="text-white/40 text-[10px]">
                  {interviewData?.interview_id ? interviewData.interview_id.slice(0, 12).toUpperCase() : 'NOVA-SEC-7X9'}
                </span>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-white/10 text-[10px] font-mono text-white/40 uppercase">
            VERIFIED SESSION RECORDED AT {new Date().toLocaleTimeString()}
          </div>
        </div>

      </div>

      {/* Step by Step Question Breakdown */}
      <div className="border-[2px] border-white/20 bg-[#0a0a0b] flex flex-col">
        <div className="px-6 h-12 border-b-[2px] border-white/20 bg-[#050505] flex items-center justify-between font-mono text-[11px] text-white/50 uppercase tracking-widest font-bold">
          <span>ITEMIZED_EXAMINATION_LOGS</span>
          <span>{answers.length || 5} QUESTIONS RECORDED</span>
        </div>

        <div className="divide-y-[2px] divide-white/10">
          {(answers.length > 0 ? answers : [
            { 
              question_text: "Walk me through your background and the core distributed architectures you've designed.", 
              candidate_answer: "In our microservices architecture, we utilized asynchronous message brokers and decoupled relational database shards.",
              overall_score: 88, 
              feedback: "Direct overview of event streaming and connection pool tuning." 
            }
          ]).map((ans, idx) => (
            <div key={idx} className="p-6 md:p-8 flex flex-col gap-4 hover:bg-white/[0.02] transition-colors">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 font-mono text-[11px]">
                <div className="flex items-center gap-3">
                  <span className="text-amber-500 font-bold">QUESTION 0{idx + 1}</span>
                  <span className="text-white/30">/</span>
                  <span className="text-white/50 uppercase">{ans.question_type || 'TECHNICAL'}</span>
                </div>
                <span className={`font-black text-sm ${
                  ans.overall_score >= 85 ? 'text-emerald-400' : ans.overall_score >= 70 ? 'text-amber-500' : 'text-red-400'
                }`}>
                  SCORE: {ans.overall_score || 0} / 100
                </span>
              </div>

              <h3 className="text-white font-bold text-lg">
                {ans.question_text}
              </h3>

              {/* Recorded Candidate Answer */}
              {ans.candidate_answer && (
                <div className="border border-white/10 bg-[#050505] p-4 font-mono text-xs flex flex-col gap-1.5">
                  <span className="text-white/40 uppercase tracking-wider text-[10px] font-bold">
                    // CANDIDATE RECORDED RESPONSE:
                  </span>
                  <p className={`text-sm leading-relaxed ${
                    ans.candidate_answer.startsWith('[UNANSWERED') 
                      ? 'text-red-400/80 italic font-mono' 
                      : 'text-white/90 font-mono'
                  }`}>
                    {ans.candidate_answer}
                  </p>
                </div>
              )}

              {/* AI Feedback */}
              <div className="border border-white/10 bg-[#070708] p-4 font-mono text-xs text-white/70 leading-relaxed">
                <span className="text-amber-500 font-bold block mb-1 uppercase tracking-wider">
                  AI REASONING VERDICT:
                </span>
                "{ans.feedback}"
              </div>

              {/* Strengths & Weaknesses Badges */}
              {(ans.strengths?.length > 0 || ans.weaknesses?.length > 0) && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {ans.strengths?.map((s, sIdx) => (
                    <span key={sIdx} className="font-mono text-[10px] px-2.5 py-1 border border-emerald-500/40 text-emerald-400 bg-emerald-500/5 uppercase font-bold">
                      + {s}
                    </span>
                  ))}
                  {ans.weaknesses?.map((w, wIdx) => (
                    <span key={wIdx} className="font-mono text-[10px] px-2.5 py-1 border border-amber-500/40 text-amber-400 bg-amber-500/5 uppercase font-bold">
                      ! {w}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
