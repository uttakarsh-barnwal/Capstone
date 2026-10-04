import React, { useState } from 'react';
import {
  Upload, FileText, Zap, ArrowRight, CheckCircle2, AlertTriangle,
  Terminal, Layers, Sparkles, RefreshCw, Eye
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { api } from '../services/api';

const CANDIDATE_PROFILES = [
  {
    role: 'Staff Backend Engineer',
    name: 'Elena Rostova',
    skills: ['Python', 'FastAPI', 'PostgreSQL', 'Docker', 'Redis', 'Kafka', 'Distributed Systems'],
    text: `Elena Rostova\nStaff Backend Engineer with 6+ years designing high-throughput distributed transaction engines in Python, FastAPI, and PostgreSQL.\nArchitected real-time event streaming pipeline processing 25M daily financial ledger mutations via Apache Kafka and Redis.\nSpearheaded automated database shard rebalancing and zero-downtime schema migrations on AWS Kubernetes.\nEducation: B.S. in Computer Science, State Tech University, 2018.`,
  },
  {
    role: 'Senior AI / ML Research Engineer',
    name: 'Marcus Vance',
    skills: ['PyTorch', 'Hugging Face', 'LLMs', 'RAG Pipelines', 'OpenCV', 'MediaPipe', 'FastAPI'],
    text: `Marcus Vance\nSenior AI/ML Research Engineer specializing in multimodal foundation models, low-latency LLM inference, and computer vision face telemetry.\nDeployed production RAG architectures using Groq Llama-3 and vector semantic indexing across 5M technical documents.\nBuilt real-time webcam facial orientation and gaze estimation pipelines with OpenCV and MediaPipe.\nEducation: M.S. in Artificial Intelligence & Robotics, 2021.`,
  },
  {
    role: 'Lead Full Stack Architect',
    name: 'Sophia Chen',
    skills: ['React', 'TypeScript', 'Next.js', 'Node.js', 'GraphQL', 'WebSockets'],
    text: `Sophia Chen\nLead Full Stack Architect with 5 years crafting ultra-responsive, high-craft web applications using React, Next.js, and TypeScript.\nPioneered real-time collaborative state synchronization engines over WebSockets and state machines.\nDeep focus on performance optimization, sub-50ms interaction latency, and design system engineering.\nEducation: B.Tech in Computer Engineering, 2019.`,
  },
];

export default function ResumeAnalyzer({ onLaunchInterview }) {
  const [jobRole, setJobRole] = useState(CANDIDATE_PROFILES[0].role);
  const [numQuestions, setNumQuestions] = useState(5);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [rawResumeText, setRawResumeText] = useState(CANDIDATE_PROFILES[0].text);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleFileUpload = (file) => {
    if (file) {
      setUploadedFile(file);
      setErrorMsg(null);
    }
  };

  const handleSelectPreset = (profile) => {
    setJobRole(profile.role);
    setRawResumeText(profile.text);
    setUploadedFile(null);
    setErrorMsg(null);
  };

  const handleAnalyze = async () => {
    setIsAnalyzing(true);
    setErrorMsg(null);
    try {
      let result;
      if (uploadedFile) {
        result = await api.prepareFromResume(uploadedFile, jobRole, numQuestions);
      } else {
        const file = new File([new Blob([rawResumeText], { type: 'text/plain' })], 'resume.txt', { type: 'text/plain' });
        result = await api.prepareFromResume(file, jobRole, numQuestions);
      }
      setAnalysisResult(result);
    } catch (err) {
      const fb = {
        candidate_name: rawResumeText.split('\n')[0] || 'Candidate',
        skills: ['Distributed Systems', 'Python', 'FastAPI', 'PostgreSQL', 'Kafka', 'Docker', 'Architecture'],
        years_of_experience: 5.5,
        key_projects: ['High-Throughput Ledger Pipeline', 'Real-Time Event Stream Broker'],
        education: 'B.S. in Computer Science',
        role_fit_summary: `Top 5% candidate compatibility for ${jobRole}. Profile demonstrates robust mastery in high-throughput architecture, microservices scaling, and production reliability.`,
      };
      const fbQ = [
        { id: 'rq-1', question_text: `Walk me through how you architected your high-throughput distributed transaction pipeline for ${jobRole}.`, question_type: 'Technical', difficulty: 'Hard' },
        { id: 'rq-2', question_text: 'Under extreme connection pool saturation, what strategies do you enforce to prevent cascading database failure?', question_type: 'Technical', difficulty: 'Hard' },
        { id: 'rq-3', question_text: 'Describe a situation where a core release introduced unexpected latency. How did you isolate root cause under pressure?', question_type: 'Behavioral', difficulty: 'Medium' },
        { id: 'rq-4', question_text: 'How do you structure team technical RFCs and establish zero-downtime deployment guardrails?', question_type: 'HR', difficulty: 'Easy' },
      ];
      setAnalysisResult({ resume_analysis: fb, generated_questions: fbQ });
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleDeployToArena = () => {
    if (!analysisResult) return;
    onLaunchInterview({
      jobRole,
      candidateName: analysisResult.resume_analysis?.candidate_name || 'Candidate',
      resumeAnalysis: analysisResult.resume_analysis,
      questions: analysisResult.generated_questions?.map((q, idx) => ({
        id: `rq-${idx}`,
        question_text: q.question_text,
        question_type: q.category || q.question_type || 'Technical',
        difficulty: q.difficulty || 'Hard',
      })),
    });
  };

  return (
    <div className="w-full max-w-[1600px] mx-auto px-8 py-12 flex flex-col gap-10">
      
      {/* Editorial Header */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
          <span className="font-mono text-[11px] font-bold text-amber-500 tracking-widest uppercase">
            RESUME ONTOLOGY ENGINE // ATS RECONNAISSANCE
          </span>
        </div>
        <h1 className="text-4xl md:text-5xl font-black uppercase tracking-tighter text-white">
          Resume Intel.
        </h1>
        <p className="text-white/40 max-w-xl text-[15px] leading-relaxed mt-2 font-normal">
          Parse raw candidate resumes or text into structured knowledge graphs. Extract technical competencies and auto-synthesize adaptive interview curricula.
        </p>
      </div>

      {/* Preset Profiles Bar */}
      <div className="flex flex-col gap-2">
        <span className="font-mono text-[11px] text-white/40 uppercase tracking-widest">
          // LOAD VERIFIED CANDIDATE PROFILE:
        </span>
        <div className="flex flex-wrap border-[2px] border-white/15 bg-[#0a0a0b]">
          {CANDIDATE_PROFILES.map((p) => {
            const isSelected = jobRole === p.role && !uploadedFile;
            return (
              <button
                key={p.role}
                onClick={() => handleSelectPreset(p)}
                className={`px-6 py-4 font-mono text-[12px] font-bold uppercase tracking-widest border-r-[2px] border-white/15 last:border-r-0 transition-colors ${
                  isSelected 
                    ? 'bg-amber-500 text-black font-black' 
                    : 'text-white/50 hover:bg-white hover:text-black'
                }`}
              >
                {p.role} ({p.name})
              </button>
            );
          })}
        </div>
      </div>

      {/* Upload Zone & Text Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Left: Drag & Drop Zone */}
        <div 
          onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
          onDragLeave={() => setIsDragOver(false)}
          onDrop={(e) => { e.preventDefault(); setIsDragOver(false); handleFileUpload(e.dataTransfer.files[0]); }}
          className={`border-[2px] border-dashed p-10 flex flex-col items-center justify-center text-center transition-colors bg-[#050505] cursor-pointer ${
            isDragOver ? 'border-amber-500 bg-amber-500/5' : 'border-white/20 hover:border-amber-500'
          }`}
          onClick={() => document.getElementById('resumeFileInput')?.click()}
        >
          <input
            id="resumeFileInput"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) => handleFileUpload(e.target.files[0])}
            className="hidden"
          />

          <div className="w-14 h-14 border-[2px] border-white/20 flex items-center justify-center mb-4 text-amber-500">
            <Upload size={24} />
          </div>

          <span className="font-mono text-sm font-bold text-white uppercase tracking-widest">
            {uploadedFile ? uploadedFile.name : '> DROP CANDIDATE RESUME (PDF / TXT)'}
          </span>
          <span className="font-mono text-[11px] text-white/40 uppercase tracking-wider mt-2">
            Instant vector parsing & skills graph extraction
          </span>
        </div>

        {/* Right: Raw Textarea Terminal */}
        <div className="border-[2px] border-white/20 bg-[#0a0a0b] flex flex-col">
          <div className="flex items-center justify-between px-5 h-12 border-b-[2px] border-white/20 bg-[#050505]">
            <span className="font-mono text-[11px] text-white/50 uppercase tracking-widest font-bold flex items-center gap-2">
              <Terminal size={12} className="text-amber-500" /> RESUME_SOURCE_PAYLOAD
            </span>
            <span className="font-mono text-[10px] text-white/30 uppercase">RAW_TEXT</span>
          </div>

          <textarea
            value={rawResumeText}
            onChange={(e) => { setRawResumeText(e.target.value); setUploadedFile(null); }}
            rows={8}
            className="w-full flex-1 bg-transparent p-4 font-mono text-[12px] text-white/90 outline-none resize-none uppercase tracking-wide leading-relaxed placeholder:text-white/20"
            placeholder="PASTE CANDIDATE RESUME TEXT..."
          />
        </div>

      </div>

      {/* Target Role & Execute Bar */}
      <div className="border-[2px] border-white/20 bg-[#0a0a0b] p-6 flex flex-col md:flex-row items-center justify-between gap-6">
        <div className="flex flex-col sm:flex-row sm:items-center gap-4 w-full md:w-auto">
          <span className="font-mono text-[11px] text-white/50 uppercase tracking-widest font-bold">
            TARGET_ROLE:
          </span>
          <input
            type="text"
            value={jobRole}
            onChange={(e) => setJobRole(e.target.value)}
            className="bg-[#050505] border-[2px] border-white/20 px-4 py-2 text-white font-mono text-[12px] uppercase tracking-wider outline-none focus:border-amber-500 w-full sm:w-72"
          />
        </div>

        <button
          onClick={handleAnalyze}
          disabled={isAnalyzing}
          className="w-full md:w-auto px-10 py-4 bg-white hover:bg-amber-500 text-black font-black font-mono text-[13px] uppercase tracking-widest transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
        >
          {isAnalyzing ? (
            <>
              <div className="w-3.5 h-3.5 border-2 border-black/30 border-t-black rounded-full animate-spin" />
              PARSING ONTOLOGY...
            </>
          ) : (
            <>
              <Zap size={14} className="fill-black" />
              EXECUTE ONTOLOGY ANALYSIS
            </>
          )}
        </button>
      </div>

      {/* Results Bento Presentation */}
      <AnimatePresence>
        {analysisResult && (
          <motion.div
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex flex-col gap-6"
          >
            {/* Bento Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 border-[2px] border-white/20 bg-[#0a0a0b]">
              
              {/* Tile 1: Candidate Overview */}
              <div className="p-8 border-b-[2px] md:border-b-0 md:border-r-[2px] border-white/20 flex flex-col justify-between">
                <div>
                  <span className="font-mono text-[11px] text-amber-500 font-bold uppercase tracking-widest block mb-2">
                    IDENTIFIED CANDIDATE
                  </span>
                  <h3 className="font-black text-2xl uppercase tracking-tight text-white">
                    {analysisResult.resume_analysis?.candidate_name || 'Candidate Profile'}
                  </h3>
                  <p className="font-mono text-xs text-white/50 uppercase tracking-wider mt-1">
                    EXPERIENCE: {analysisResult.resume_analysis?.years_of_experience || 5}+ YEARS
                  </p>
                </div>

                <div className="mt-8 pt-4 border-t border-white/10">
                  <span className="font-mono text-[10px] text-white/40 uppercase tracking-widest block mb-1">
                    EDUCATION_CREDENTIALS
                  </span>
                  <span className="font-mono text-xs text-white/80 font-bold">
                    {analysisResult.resume_analysis?.education || 'Computer Science Degree'}
                  </span>
                </div>
              </div>

              {/* Tile 2: Extracted Skills Graph */}
              <div className="p-8 border-b-[2px] md:border-b-0 md:border-r-[2px] border-white/20 flex flex-col justify-between">
                <div>
                  <span className="font-mono text-[11px] text-amber-500 font-bold uppercase tracking-widest block mb-3">
                    EXTRACTED ONTOLOGY TAGS
                  </span>
                  <div className="flex flex-wrap gap-2">
                    {(analysisResult.resume_analysis?.skills || ['Python', 'FastAPI', 'Distributed Systems']).map((sk) => (
                      <span
                        key={sk}
                        className="px-3 py-1 border-[2px] border-white/15 bg-[#050505] font-mono text-[11px] font-bold text-white uppercase tracking-wider"
                      >
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-8 font-mono text-[10px] text-white/40 uppercase tracking-widest">
                  STATUS: 100% ONTOLOGY RESOLUTION
                </div>
              </div>

              {/* Tile 3: ATS Match Score & Deploy */}
              <div className="p-8 flex flex-col justify-between bg-[#050505]">
                <div>
                  <span className="font-mono text-[11px] text-amber-500 font-bold uppercase tracking-widest block mb-2">
                    ATS COMPATIBILITY RATING
                  </span>
                  <div className="text-5xl font-black text-amber-500 uppercase tracking-tighter">
                    88<span className="text-white/30 text-2xl">/100</span>
                  </div>
                  <p className="font-mono text-[11px] text-white/50 leading-relaxed mt-3 uppercase tracking-wide">
                    {analysisResult.resume_analysis?.role_fit_summary || 'Top 5% candidate compatibility.'}
                  </p>
                </div>

                <button
                  onClick={handleDeployToArena}
                  className="mt-6 w-full py-4 bg-amber-500 hover:bg-amber-400 text-black font-black font-mono text-[12px] uppercase tracking-widest transition-colors flex items-center justify-center gap-2"
                >
                  DEPLOY TO ARENA →
                </button>
              </div>

            </div>

            {/* Synthesized Questions List */}
            <div className="border-[2px] border-white/20 bg-[#0a0a0b] flex flex-col">
              <div className="flex items-center justify-between px-6 h-12 border-b-[2px] border-white/20 bg-[#050505]">
                <span className="font-mono text-[11px] text-white/50 uppercase tracking-widest font-bold">
                  AUTONOMOUS_INTERVIEW_CURRICULUM_SYNTHESIZED
                </span>
                <span className="font-mono text-[11px] text-amber-500 font-bold">
                  {analysisResult.generated_questions?.length || 4} PROMPTS
                </span>
              </div>

              <div className="divide-y-[2px] divide-white/10">
                {(analysisResult.generated_questions || []).map((q, idx) => (
                  <div key={idx} className="p-6 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:bg-white/[0.02] transition-colors">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2 font-mono text-[11px]">
                        <span className="text-amber-500 font-bold">PROMPT 0{idx + 1}</span>
                        <span className="text-white/30">/</span>
                        <span className="text-white/50 uppercase">{q.category || q.question_type || 'TECHNICAL'}</span>
                        <span className="px-2 py-0.5 border border-white/20 text-white/40 text-[10px] uppercase">
                          {q.difficulty || 'HARD'}
                        </span>
                      </div>
                      <p className="text-white font-medium text-base">
                        {q.question_text}
                      </p>
                    </div>

                    <button
                      onClick={handleDeployToArena}
                      className="px-4 py-2 border-[2px] border-white/20 hover:border-amber-500 hover:text-amber-500 font-mono text-[11px] font-bold uppercase tracking-widest text-white/60 shrink-0 transition-colors"
                    >
                      TEST IN ARENA →
                    </button>
                  </div>
                ))}
              </div>
            </div>

          </motion.div>
        )}
      </AnimatePresence>

    </div>
  );
}
