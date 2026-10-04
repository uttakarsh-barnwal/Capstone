import React, { useState, useEffect } from 'react';
import { X, Key, Volume2, Save, Cpu, Check } from 'lucide-react';

export default function SettingsModal({ isOpen, onClose }) {
  const [groqKey, setGroqKey] = useState('');
  const [groqModel, setGroqModel] = useState('llama-3.3-70b-versatile');
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [savedSuccess, setSavedSuccess] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setGroqKey(localStorage.getItem('nova_groq_api_key') || '');
      setGroqModel(localStorage.getItem('nova_groq_model') || 'llama-3.3-70b-versatile');
      setVoiceEnabled(localStorage.getItem('nova_voice_enabled') !== 'false');
      setSavedSuccess(false);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleSave = () => {
    localStorage.setItem('nova_groq_api_key', groqKey.trim());
    localStorage.setItem('nova_groq_model', groqModel);
    localStorage.setItem('nova_voice_enabled', voiceEnabled.toString());
    setSavedSuccess(true);
    setTimeout(onClose, 600);
  };

  return (
    <div
      onClick={(e) => e.target === e.currentTarget && onClose()}
      className="fixed inset-0 bg-black/85 flex items-center justify-center z-[1000] p-4 select-none"
    >
      <div className="w-full max-w-lg border-[2px] border-white/20 bg-[#0a0a0b] shadow-[0_0_60px_rgba(0,0,0,0.9)] flex flex-col">
        
        {/* Header Bar */}
        <div className="px-6 h-14 border-b-[2px] border-white/20 bg-[#050505] flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2.5">
            <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
            <span className="font-mono text-[12px] font-bold text-white uppercase tracking-widest">
              SYSTEM_CONFIGURATION // TELEMETRY
            </span>
          </div>

          <button
            onClick={onClose}
            className="p-1.5 border-[2px] border-white/20 hover:border-amber-500 hover:text-amber-500 text-white/50 transition-colors"
            title="Close"
          >
            <X size={15} />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 md:p-8 flex flex-col gap-6 font-mono">
          
          {/* Groq API Key Input */}
          <div className="flex flex-col gap-2">
            <label className="text-[11px] text-white/50 uppercase tracking-widest flex items-center gap-2">
              <Key size={12} className="text-amber-500" /> GROQ_API_KEY_OVERRIDE
            </label>
            <input
              type="password"
              value={groqKey}
              onChange={(e) => setGroqKey(e.target.value)}
              placeholder="gsk_..."
              className="bg-[#050505] border-[2px] border-white/20 focus:border-amber-500 p-3 text-white text-xs outline-none uppercase tracking-wider"
            />
            <span className="text-[10px] text-white/30 uppercase tracking-wider">
              Leave blank to use preconfigured server-side LLM credentials.
            </span>
          </div>

          {/* Inference Model Selector */}
          <div className="flex flex-col gap-2">
            <label className="text-[11px] text-white/50 uppercase tracking-widest flex items-center gap-2">
              <Cpu size={12} className="text-amber-500" /> INFERENCE_ENGINE_MODEL
            </label>
            <select
              value={groqModel}
              onChange={(e) => setGroqModel(e.target.value)}
              className="bg-[#050505] border-[2px] border-white/20 focus:border-amber-500 p-3 text-white text-xs outline-none uppercase tracking-wider cursor-pointer"
            >
              <option value="llama-3.3-70b-versatile">LLAMA-3.3-70B-VERSATILE (ULTRA SPEED)</option>
              <option value="llama3-70b-8192">LLAMA3-70B-8192 (HIGH REASONING)</option>
              <option value="llama3-8b-8192">LLAMA3-8B-8192 (SUB-20MS)</option>
              <option value="mixtral-8x7b-32768">MIXTRAL-8X7B (MOE CONTEXT)</option>
            </select>
          </div>

          {/* Voice Speech Synthesis Toggle */}
          <div className="border-[2px] border-white/10 bg-[#050505] p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Volume2 size={16} className="text-amber-500" />
              <div>
                <span className="text-xs font-bold text-white uppercase tracking-wider block">
                  SYNTHETIC AUDIO PROMPTS
                </span>
                <span className="text-[10px] text-white/40 uppercase tracking-wider">
                  Read interview questions via web speech synthesizer
                </span>
              </div>
            </div>

            <button
              onClick={() => setVoiceEnabled(!voiceEnabled)}
              className={`px-4 py-1.5 border-[2px] text-[11px] font-bold uppercase tracking-widest transition-colors ${
                voiceEnabled 
                  ? 'border-amber-500 bg-amber-500 text-black' 
                  : 'border-white/20 text-white/40 hover:border-white'
              }`}
            >
              {voiceEnabled ? 'ENABLED' : 'DISABLED'}
            </button>
          </div>

          {/* Save Action */}
          <button
            onClick={handleSave}
            className="w-full py-4 bg-white hover:bg-amber-500 text-black font-black font-mono text-[12px] uppercase tracking-widest transition-colors flex items-center justify-center gap-2 mt-2"
          >
            {savedSuccess ? (
              <>
                <Check size={14} />
                CONFIGURATION SAVED
              </>
            ) : (
              <>
                <Save size={14} />
                SAVE CONFIGURATION
              </>
            )}
          </button>

        </div>

      </div>
    </div>
  );
}
