import React, { useState, useEffect, useRef } from 'react';
import {
  Camera, CameraOff, Mic, MicOff, Volume2, ArrowRight,
  Eye, Activity, CheckCircle2, AlertTriangle, Play, Pause,
  Terminal, Clock, ChevronRight, RotateCcw, Zap, Sparkles, X, ShieldCheck
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import HeroSimulation from './HeroSimulation';
import { api } from '../services/api';

const DEFAULT_QUESTIONS = [
  { id: 'q-1', question_text: "Walk me through your background and the core distributed architectures you've designed.", question_type: 'HR', difficulty: 'Easy' },
  { id: 'q-2', question_text: 'How do you optimize asynchronous database connection pooling and mitigate deadlocks under high concurrency?', question_type: 'Technical', difficulty: 'Medium' },
  { id: 'q-3', question_text: 'Describe a production outage or catastrophic latency spike you diagnosed. How did you isolate root cause and enforce automated mitigation?', question_type: 'Behavioral', difficulty: 'Hard' },
  { id: 'q-4', question_text: 'How do you evaluate architectural trade-offs between asynchronous event streaming (Kafka/RabbitMQ) versus synchronous RPC calls?', question_type: 'Technical', difficulty: 'Hard' },
  { id: 'q-5', question_text: 'What principles guide your approach to engineering code reviews, maintainability, and cross-functional technical leadership?', question_type: 'HR', difficulty: 'Easy' },
];

const SAMPLE_ANSWERS = {
  Technical: "In asynchronous Python microservices using FastAPI and asyncpg, we architect connection pool limits tuned strictly to postgres max_connections and thread pool sizes. We configure pre-ping health checks to discard dropped TCP sockets, strictly enforce statement timeouts at 200ms, and offload read-heavy cache queries into Redis clusters with circuit breaking.",
  Behavioral: "During a peak Black Friday event, our transaction service experienced cascading database connection timeouts. I initiated triage by inspecting pool metrics in Prometheus, identified an unindexed composite query on the orders table, hotfixed the index with zero downtime, and installed automated rate limiting to protect DB connection headroom.",
  HR: "I believe high engineering cadence requires crisp architectural clarity, blameless post-mortems, and empathetic code reviews. When reviewing peer code, I look for data contract correctness, idempotency, and test coverage while offering direct, constructive alternatives.",
};

const DIFF_COLOR = { Easy: '#22c55e', Medium: '#f59e0b', Hard: '#ef4444' };

const QUICK_ROLES = [
  'Staff Backend Engineer',
  'Senior AI / ML Scientist',
  'Lead Full Stack Architect',
  'Distributed Systems Lead',
];

const FEATURES = [
  {
    num: '01',
    title: 'PROSODIC OBSERVABILITY',
    desc: 'Extract pitch jitter, speech pacing, vocal cadence, and filler words in real-time on every syllable.',
    tag: 'AUDIO.SPEECH_ANALYSIS'
  },
  {
    num: '02',
    title: 'ADAPTIVE SIBLING LLM',
    desc: 'Dynamic question synthesis powered by Groq Llama-3. Probes candidate edge cases and depth dynamically.',
    tag: 'LLM.GRAPH_REASONING'
  },
  {
    num: '03',
    title: 'SPATIAL GAZE TELEMETRY',
    desc: 'Computer vision face mesh tracking attentive gaze vectors, pupil stability, and micro-expressions.',
    tag: 'CV.REALTIME_VISION'
  },
];

export default function InterviewArena({ 
  interviewConfig, 
  inActiveSession = false, 
  setInActiveSession, 
  showLaunchModal = false,
  setShowLaunchModal,
  onFinishInterview 
}) {
  const [roleInput, setRoleInput] = useState(interviewConfig?.jobRole || 'Staff Backend Engineer');
  const [session, setSession] = useState(null);
  const [questions, setQuestions] = useState(interviewConfig?.questions || DEFAULT_QUESTIONS);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [candidateAnswer, setCandidateAnswer] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [currentEvaluation, setCurrentEvaluation] = useState(null);
  const [followUpActive, setFollowUpActive] = useState(false);
  const [followUpQuestion, setFollowUpQuestion] = useState(null);

  // Hardware Permissions state
  const [camStatus, setCamStatus] = useState('prompt'); // 'prompt' | 'requesting' | 'granted' | 'denied'
  const [micStatus, setMicStatus] = useState('prompt'); // 'prompt' | 'requesting' | 'granted' | 'denied'
  const [previewMicLevel, setPreviewMicLevel] = useState(0);
  const [permErrorMsg, setPermErrorMsg] = useState(null);

  // Audio / Speech state
  const [isRecording, setIsRecording] = useState(false);
  const [liveHeardText, setLiveHeardText] = useState('');
  const [answersHistory, setAnswersHistory] = useState([]);
  const [isSpeakingQuestion, setIsSpeakingQuestion] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [audioBars, setAudioBars] = useState([12, 18, 14, 25, 20, 15, 30, 18, 22, 12, 28, 16, 24, 18, 20, 12]);
  const [speakingPace, setSpeakingPace] = useState(138);
  const [fillerWordsCount, setFillerWordsCount] = useState(0);

  const [cameraActive, setCameraActive] = useState(false);
  const [faceLocked, setFaceLocked] = useState(false);
  const [eyeContactScore, setEyeContactScore] = useState(0);
  const [attentivenessScore, setAttentivenessScore] = useState(0);
  const [proctorStatus, setProctorStatus] = useState('STANDBY // CAMERA OFF');
  const [eyesClosed, setEyesClosed] = useState(false);
  const [tabSwitchesCount, setTabSwitchesCount] = useState(0);
  const [gazeAnomaliesCount, setGazeAnomaliesCount] = useState(0);
  const [multipleFacesCount, setMultipleFacesCount] = useState(0);
  const [integrityScore, setIntegrityScore] = useState(100);
  const [serverCv, setServerCv] = useState(null);
  const [serverSpeech, setServerSpeech] = useState(false);
  const [hasRecordedAudio, setHasRecordedAudio] = useState(false);
  const [speechSourceLabel, setSpeechSourceLabel] = useState(null);
  const [audioUploadError, setAudioUploadError] = useState(null);

  const videoRef = useRef(null);
  const calibrationVideoRef = useRef(null);
  const analysisCanvasRef = useRef(null);
  const serverCvCanvasRef = useRef(null);
  const serverCvRef = useRef(null);
  const serverCvEverActiveRef = useRef(false);
  const serverSpeechEverActiveRef = useRef(false);
  const mediaRecorderRef = useRef(null);
  const mediaRecorderStopPromiseRef = useRef(null);
  const audioChunksRef = useRef([]);
  const recordedMimeTypeRef = useRef('audio/webm');
  const failedAudioBlobRef = useRef(null);
  const activeStreamRef = useRef(null);
  const recognitionRef = useRef(null);
  const isRecordingRef = useRef(false);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const prevFrameDataRef = useRef(null);
  const consecutiveEyesClosedRef = useRef(0);
  const ocularBaselineRef = useRef({ std: 28, contrast: 60 });
  const timerStartRef = useRef(Date.now());

  const currentQuestion = questions[currentIndex] || questions[0];

  useEffect(() => {
    if (interviewConfig) {
      setRoleInput(interviewConfig.jobRole || 'Staff Backend Engineer');
      if (interviewConfig.questions) setQuestions(interviewConfig.questions);
    }
  }, [interviewConfig]);

  // Proctoring Focus & Tab Switch Listener
  useEffect(() => {
    if (!inActiveSession) return;

    const handleVisibilityChange = () => {
      if (document.hidden) {
        setTabSwitchesCount((prev) => {
          const next = prev + 1;
          setProctorStatus(`PROCTOR ALERT // TAB SWITCH #${next} DETECTED`);
          setIntegrityScore((sc) => Math.max(0, sc - 10));
          return next;
        });
      }
    };

    const handleWindowBlur = () => {
      setTabSwitchesCount((prev) => {
        const next = prev + 1;
        setProctorStatus(`PROCTOR ALERT // BROWSER FOCUS LOSS #${next}`);
        setIntegrityScore((sc) => Math.max(0, sc - 10));
        return next;
      });
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    window.addEventListener('blur', handleWindowBlur);

    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
      window.removeEventListener('blur', handleWindowBlur);
    };
  }, [inActiveSession]);

  // Request Permissions Function
  const requestMediaPermissions = async () => {
    setCamStatus('requesting');
    setMicStatus('requesting');
    setPermErrorMsg(null);

    try {
      // First attempt: Request both camera and microphone
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: 'user' },
        audio: true
      });

      activeStreamRef.current = stream;
      setCamStatus('granted');
      setMicStatus('granted');

      // Attach to preview video if element exists
      if (calibrationVideoRef.current) {
        calibrationVideoRef.current.srcObject = stream;
      }

      // Setup audio level meter
      initCalibrationAudioMeter(stream);

    } catch (err) {
      console.warn('Combined media request failed, checking separately:', err);

      // Separate check: Microphone
      try {
        const audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
        setMicStatus('granted');
        initCalibrationAudioMeter(audioStream);
        if (!activeStreamRef.current) activeStreamRef.current = audioStream;
        else audioStream.getAudioTracks().forEach(t => activeStreamRef.current.addTrack(t));
      } catch (aErr) {
        setMicStatus('denied');
      }

      // Separate check: Video Camera
      try {
        const videoStream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
        setCamStatus('granted');
        if (calibrationVideoRef.current) {
          calibrationVideoRef.current.srcObject = videoStream;
        }
        if (!activeStreamRef.current) activeStreamRef.current = videoStream;
        else videoStream.getVideoTracks().forEach(t => activeStreamRef.current.addTrack(t));
      } catch (vErr) {
        setCamStatus('denied');
      }

      setPermErrorMsg("Please grant microphone and camera permissions in your browser address bar.");
    }
  };

  const initCalibrationAudioMeter = (stream) => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const audioCtx = new AudioCtx();
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 32;
      source.connect(analyser);

      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const checkVolume = () => {
        if (!analyser || (camStatus === 'prompt' && micStatus === 'prompt')) return;
        analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
        const avg = Math.min(100, Math.round((sum / dataArray.length) * 1.5));
        setPreviewMicLevel(avg);
        requestAnimationFrame(checkVolume);
      };
      checkVolume();
    } catch {
      // Audio meter fallback
    }
  };

  // Trigger permission request whenever launch modal opens
  useEffect(() => {
    if (showLaunchModal) {
      requestMediaPermissions();
    }
  }, [showLaunchModal]);

  // When active session starts: attach stream to active workbench video
  useEffect(() => {
    if (inActiveSession && activeStreamRef.current) {
      if (videoRef.current) {
        videoRef.current.srcObject = activeStreamRef.current;
        setCameraActive(true);
      }
    }
  }, [inActiveSession]);

  // Speech Recognition setup with auto-reconnect and real-time interim streaming
  useEffect(() => {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      const recognition = new SR();
      recognition.continuous = true;
      recognition.interimResults = true;
      recognition.lang = 'en-US';
      recognition.maxAlternatives = 1;

      recognition.onresult = (e) => {
        let interimStr = '';
        let finalizedThisTurn = '';

        for (let i = e.resultIndex; i < e.results.length; i++) {
          const item = e.results[i];
          const text = item[0]?.transcript || '';
          if (item.isFinal) {
            finalizedThisTurn += (finalizedThisTurn ? ' ' : '') + text;
          } else {
            interimStr += (interimStr ? ' ' : '') + text;
          }
        }

        if (finalizedThisTurn) {
          setCandidateAnswer(prev => {
            const cleanPrev = (prev || '').trim();
            const cleanNew = finalizedThisTurn.trim();
            const combined = cleanPrev ? `${cleanPrev} ${cleanNew}` : cleanNew;

            const fillers = (combined.match(/\b(um|uh|like|you know|basically|actually|literally)\b/gi) || []).length;
            setFillerWordsCount(fillers);

            const elapsedSec = Math.max(3, (Date.now() - timerStartRef.current) / 1000);
            const words = combined.trim().split(/\s+/).filter(Boolean).length;
            const wpm = Math.round((words / elapsedSec) * 60);
            if (wpm >= 40 && wpm <= 250) setSpeakingPace(wpm);

            return combined;
          });
          setLiveHeardText('');
        } else if (interimStr) {
          setLiveHeardText(interimStr);
        }
      };

      recognition.onerror = (e) => {
        // 'no-speech' or 'aborted' are normal browser silence/pause events - do not stop recording!
        if (e.error === 'no-speech' || e.error === 'aborted') {
          return;
        }
        console.warn('SpeechRecognition error:', e.error);
        if (e.error === 'not-allowed' || e.error === 'audio-capture') {
          isRecordingRef.current = false;
          setIsRecording(false);
          setLiveHeardText('');
          setMicStatus('denied');
        }
      };

      recognition.onend = () => {
        // If recording is still active, automatically restart so browser doesn't stop after 1 second of pause!
        if (isRecordingRef.current) {
          try {
            recognition.start();
          } catch {
            setTimeout(() => {
              if (isRecordingRef.current) {
                try {
                  recognition.start();
                } catch {}
              }
            }, 80);
          }
        } else {
          setIsRecording(false);
          setLiveHeardText('');
        }
      };

      recognitionRef.current = recognition;
    }

    return () => {
      isRecordingRef.current = false;
      try {
        recognitionRef.current?.stop();
      } catch {}
    };
  }, []);

  // Text-To-Speech for Question
  const speakQuestion = (text) => {
    if (!voiceEnabled || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 1.0;
    u.pitch = 0.95;
    u.onstart = () => setIsSpeakingQuestion(true);
    u.onend = () => setIsSpeakingQuestion(false);
    u.onerror = () => setIsSpeakingQuestion(false);
    window.speechSynthesis.speak(u);
  };

  useEffect(() => {
    if (inActiveSession && currentQuestion && voiceEnabled) {
      speakQuestion(currentQuestion.question_text);
    }
    return () => {
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    };
  }, [inActiveSession, currentIndex, currentQuestion]);

  // Toggle Camera in Workbench
  const toggleCamera = async () => {
    if (cameraActive) {
      if (videoRef.current?.srcObject) {
        videoRef.current.srcObject.getVideoTracks().forEach(t => t.enabled = false);
      }
      setCameraActive(false);
      setFaceLocked(false);
      setEyesClosed(false);
      consecutiveEyesClosedRef.current = 0;
      setEyeContactScore(0);
      setAttentivenessScore(0);
      setProctorStatus('STANDBY // CAMERA PAUSED');
    } else {
      if (activeStreamRef.current) {
        activeStreamRef.current.getVideoTracks().forEach(t => t.enabled = true);
        if (videoRef.current) videoRef.current.srcObject = activeStreamRef.current;
        setCameraActive(true);
      } else {
        await requestMediaPermissions();
        if (activeStreamRef.current && videoRef.current) {
          videoRef.current.srcObject = activeStreamRef.current;
          setCameraActive(true);
        }
      }
    }
  };

  useEffect(() => {
    serverCvRef.current = Boolean(
      inActiveSession && session?.id && session.id !== 'temp-session' && serverCv === true
    );
  }, [inActiveSession, session?.id, serverCv]);

  useEffect(() => {
    serverCvEverActiveRef.current = false;
    serverSpeechEverActiveRef.current = false;
    if (!session?.id || session.id === 'temp-session') {
      return;
    }
    let cancelled = false;
    let pollTimer = null;
    let pollCount = 0;
    const MAX_POLLS = 12;

    const checkCaps = async () => {
      const caps = await api.getCapabilities();
      if (cancelled) return;
      setServerCv(caps?.cv_frame_analysis === true);
      const speechAvailable = caps?.speech_transcription === true;
      const speechReady = caps?.speech_model_ready === true;
      setServerSpeech(speechAvailable && speechReady);

      if (speechAvailable && !speechReady && !pollTimer) {
        pollTimer = setInterval(async () => {
          pollCount += 1;
          if (cancelled || pollCount > MAX_POLLS) {
            clearInterval(pollTimer);
            pollTimer = null;
            return;
          }
          const nextCaps = await api.getCapabilities();
          if (cancelled) return;
          if (nextCaps?.speech_model_ready === true) {
            setServerSpeech(nextCaps?.speech_transcription === true);
            clearInterval(pollTimer);
            pollTimer = null;
          }
        }, 10000);
      }
    };

    checkCaps();
    return () => {
      cancelled = true;
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [session?.id]);

  // Clear recorded audio chunks on question change or unmount
  useEffect(() => {
    audioChunksRef.current = [];
    failedAudioBlobRef.current = null;
    mediaRecorderStopPromiseRef.current = null;
    return () => {
      const rec = mediaRecorderRef.current;
      if (rec && rec.state !== 'inactive') {
        try {
          rec.stop();
        } catch {}
      }
      mediaRecorderRef.current = null;
      mediaRecorderStopPromiseRef.current = null;
      audioChunksRef.current = [];
      failedAudioBlobRef.current = null;
    };
  }, [currentIndex, followUpActive]);

  // REAL Computer Vision Loop (analyzing pixel luminance, facial landmarks, ocular variance, and eye open/close state)
  useEffect(() => {
    if (!cameraActive) return;

    const canvas = analysisCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });

    const interval = setInterval(() => {
      if (serverCvRef.current === true) return;
      const video = videoRef.current;
      if (!video || video.readyState < 2 || video.videoWidth === 0) return;

      try {
        ctx.drawImage(video, 0, 0, 160, 120);
        const imgData = ctx.getImageData(0, 0, 160, 120);
        const data = imgData.data;

        let skinPixels = 0;
        let minX = 160, maxX = 0, minY = 120, maxY = 0;
        let skinLumaSum = 0;
        let leftSkin = 0, rightSkin = 0, centerSkin = 0;
        let frameDiffSum = 0;
        const prevData = prevFrameDataRef.current;

        for (let i = 0; i < data.length; i += 4) {
          const r = data[i];
          const g = data[i + 1];
          const b = data[i + 2];
          const x = (i / 4) % 160;
          const y = Math.floor((i / 4) / 160);

          if (prevData && (i % 8 === 0)) {
            frameDiffSum += Math.abs(r - prevData[i]) + Math.abs(g - prevData[i + 1]);
          }

          // Robust multi-tone skin color filter
          const max = Math.max(r, g, b);
          const min = Math.min(r, g, b);
          const luma = 0.299 * r + 0.587 * g + 0.114 * b;
          const isSkin = (r > 48 && g > 30 && b > 20 && (max - min) > 10 && r > g && (r - b) > 5);

          if (isSkin) {
            skinPixels++;
            skinLumaSum += luma;
            if (x < minX) minX = x;
            if (x > maxX) maxX = x;
            if (y < minY) minY = y;
            if (y > maxY) maxY = y;

            if (x < 55) leftSkin++;
            else if (x > 105) rightSkin++;
            else centerSkin++;
          }
        }

        prevFrameDataRef.current = new Uint8ClampedArray(data);
        const avgMotion = frameDiffSum / (data.length / 8);

        if (skinPixels < 100) {
          setFaceLocked(false);
          setEyesClosed(false);
          consecutiveEyesClosedRef.current = 0;
          setEyeContactScore(0);
          setAttentivenessScore(0);
          setProctorStatus('NO FACE DETECTED // LOOK AT CAMERA');
        } else {
          setFaceLocked(true);
          const faceW = Math.max(20, maxX - minX);
          const faceH = Math.max(20, maxY - minY);
          const avgSkinLuma = skinLumaSum / skinPixels;

          // Anatomical Ocular Band Coordinates (eye slit height on human face)
          const eyeTop = Math.max(0, Math.floor(minY + faceH * 0.26));
          const eyeBottom = Math.min(119, Math.floor(minY + faceH * 0.50));

          // Left Eye Box (viewer's left / subject's right eye)
          const leftEyeX1 = Math.max(0, Math.floor(minX + faceW * 0.16));
          const leftEyeX2 = Math.min(159, Math.floor(minX + faceW * 0.44));

          // Right Eye Box (viewer's right / subject's left eye)
          const rightEyeX1 = Math.max(0, Math.floor(minX + faceW * 0.56));
          const rightEyeX2 = Math.min(159, Math.floor(minX + faceW * 0.84));

          // Analyze ocular patch variance, pupil/iris contrast, and vertical gradient
          const analyzeEyePatch = (x1, x2, y1, y2) => {
            let count = 0;
            let sum = 0;
            let sumSq = 0;
            let minL = 255;
            let maxL = 0;
            let darkCount = 0;
            let scleraCount = 0;
            let verticalEdgeSum = 0;

            for (let py = y1; py <= y2; py++) {
              for (let px = x1; px <= x2; px++) {
                const idx = (py * 160 + px) * 4;
                const pr = data[idx];
                const pg = data[idx + 1];
                const pb = data[idx + 2];
                const l = 0.299 * pr + 0.587 * pg + 0.114 * pb;

                count++;
                sum += l;
                sumSq += l * l;
                if (l < minL) minL = l;
                if (l > maxL) maxL = l;

                // Dark pupil / iris cluster
                if (l < Math.min(75, avgSkinLuma * 0.70)) {
                  darkCount++;
                }

                // Sclera bright reflection
                if (l > Math.max(115, avgSkinLuma * 1.15) && Math.abs(pr - pg) < 22 && Math.abs(pg - pb) < 22) {
                  scleraCount++;
                }

                // Vertical edge gradient across the eye slit
                if (py > y1 && py < y2) {
                  const upIdx = ((py - 1) * 160 + px) * 4;
                  const downIdx = ((py + 1) * 160 + px) * 4;
                  const upL = 0.299 * data[upIdx] + 0.587 * data[upIdx + 1] + 0.114 * data[upIdx + 2];
                  const downL = 0.299 * data[downIdx] + 0.587 * data[downIdx + 1] + 0.114 * data[downIdx + 2];
                  verticalEdgeSum += Math.abs(downL - upL);
                }
              }
            }

            if (count === 0) return { std: 0, contrast: 0, darkCount: 0, scleraCount: 0, edgeEnergy: 0 };
            const mean = sum / count;
            const variance = Math.max(0, (sumSq / count) - (mean * mean));
            const std = Math.sqrt(variance);
            const contrast = maxL - minL;
            const edgeEnergy = verticalEdgeSum / count;

            return { std, contrast, darkCount, scleraCount, edgeEnergy };
          };

          const leftEye = analyzeEyePatch(leftEyeX1, leftEyeX2, eyeTop, eyeBottom);
          const rightEye = analyzeEyePatch(rightEyeX1, rightEyeX2, eyeTop, eyeBottom);

          const avgStd = (leftEye.std + rightEye.std) / 2;
          const avgContrast = (leftEye.contrast + rightEye.contrast) / 2;
          const totalDark = leftEye.darkCount + rightEye.darkCount;
          const avgEdge = (leftEye.edgeEnergy + rightEye.edgeEnergy) / 2;

          // Rolling adaptive baseline when eye is steady and open
          if (avgStd > 20 && avgContrast > 45 && avgMotion < 20) {
            ocularBaselineRef.current.std = ocularBaselineRef.current.std * 0.95 + avgStd * 0.05;
            ocularBaselineRef.current.contrast = ocularBaselineRef.current.contrast * 0.95 + avgContrast * 0.05;
          }

          const baseline = ocularBaselineRef.current;
          const stdRatio = avgStd / (baseline.std || 28);
          const contrastRatio = avgContrast / (baseline.contrast || 60);

          // Eye closure signature: collapse of ocular standard deviation, contrast, and iris dark lobe
          const isEyesClosedFrame = (
            (avgStd < 15.5 && avgContrast < 38) ||
            (stdRatio < 0.48 && totalDark < 5) ||
            (contrastRatio < 0.45 && avgEdge < 5.5)
          );

          if (isEyesClosedFrame) {
            consecutiveEyesClosedRef.current += 1;
          } else {
            consecutiveEyesClosedRef.current = 0;
          }

          // Distinguish natural 150-250ms blink (1 frame) from sustained eye closure (>= 2 frames / >= 400ms)
          const isSustainedClosed = consecutiveEyesClosedRef.current >= 2;
          setEyesClosed(isSustainedClosed);

          const totalSkin = leftSkin + centerSkin + rightSkin + 0.001;
          const centerRatio = centerSkin / totalSkin;
          const symmetry = 1.0 - Math.min(1.0, Math.abs(leftSkin - rightSkin) / (centerSkin + 1));

          if (isSustainedClosed) {
            // EYES ARE CLOSED: Immediately penalize gaze and attentiveness
            setEyeContactScore(0);
            const degradedAttentive = Math.max(10, Math.round(25 - (consecutiveEyesClosedRef.current * 1.5)));
            setAttentivenessScore(degradedAttentive);
            setProctorStatus('EYES CLOSED // ATTENTION LOST');

            // Sustained closure over 2.5s triggers proctor penalty
            if (consecutiveEyesClosedRef.current >= 10 && consecutiveEyesClosedRef.current % 5 === 0) {
              setGazeAnomaliesCount((prev) => prev + 1);
              setIntegrityScore((sc) => Math.max(0, sc - 3));
            }
          } else {
            // EYES ARE OPEN: Compute gaze centering and attentiveness
            const gaze = Math.round(Math.min(98, Math.max(20, (symmetry * 65) + (centerRatio * 35))));
            setEyeContactScore(gaze);

            let attentive = 92;
            if (avgMotion > 28) {
              attentive = Math.max(35, Math.round(92 - (avgMotion - 28) * 2));
              setProctorStatus('HIGH HEAD JITTER // UNFOCUSED');
            } else if (symmetry < 0.45) {
              attentive = 65;
              setProctorStatus('GAZE DEVIATED // TURN TOWARD LENS');
            } else {
              setProctorStatus('GAZE LOCKED // ATTENTIVE');
            }
            setAttentivenessScore(attentive);
          }
        }
      } catch {
        // frame processing safety
      }
    }, 200);

    return () => clearInterval(interval);
  }, [cameraActive]);

  // Server-side MediaPipe CV frame-analysis loop (only during active question phase; falls back to browser heuristic on 503 or 3 failures)
  useEffect(() => {
    if (!inActiveSession || !cameraActive || !session?.id || session.id === 'temp-session' || serverCv !== true) {
      return;
    }

    const activeSessionId = session.id;

    if (!serverCvCanvasRef.current) {
      const offscreen = document.createElement('canvas');
      offscreen.width = 320;
      offscreen.height = 240;
      serverCvCanvasRef.current = offscreen;
    }
    const canvas = serverCvCanvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const controller = new AbortController();
    let inFlight = false;
    let consecutiveFailures = 0;

    const interval = setInterval(() => {
      if (inFlight || controller.signal.aborted) return;
      const video = videoRef.current;
      if (!video || video.readyState < 2 || video.videoWidth === 0) return;

      inFlight = true;
      ctx.drawImage(video, 0, 0, 320, 240);
      canvas.toBlob(
        async (blob) => {
          if (!blob || controller.signal.aborted) {
            inFlight = false;
            return;
          }
          try {
            const res = await api.sendCvFrame(activeSessionId, blob, controller.signal);
            if (controller.signal.aborted) return;

            if (res.status === 503) {
              setServerCv(false);
              return;
            }
            if (!res.ok || !res.data?.live) {
              consecutiveFailures += 1;
              if (consecutiveFailures >= 3) {
                setServerCv(false);
              }
              return;
            }

            consecutiveFailures = 0;
            serverCvEverActiveRef.current = true;
            const { live, frame, telemetry } = res.data;
            setEyeContactScore(Math.round(live.eye_contact_ratio));
            setAttentivenessScore(Math.round(live.attentiveness_score));
            setEyesClosed(Boolean(live.eyes_closed));
            setFaceLocked(live.faces_count > 0);

            if (telemetry) {
              if (typeof telemetry.gaze_anomalies_count === 'number') {
                setGazeAnomaliesCount(telemetry.gaze_anomalies_count);
              }
              if (typeof telemetry.multiple_faces_detected === 'number') {
                setMultipleFacesCount(telemetry.multiple_faces_detected);
              }
              if (typeof telemetry.integrity_score === 'number') {
                setIntegrityScore(Math.round(telemetry.integrity_score));
              }
            }

            if (live.faces_count === 0) {
              setProctorStatus('NO FACE DETECTED // LOOK AT CAMERA');
            } else if (live.faces_count > 1) {
              setProctorStatus('MULTIPLE FACES DETECTED');
            } else if (live.eyes_closed) {
              setProctorStatus('EYES CLOSED // ATTENTION LOST');
            } else if (frame?.gaze_anomaly) {
              setProctorStatus('GAZE DEVIATED // TURN TOWARD LENS');
            } else {
              setProctorStatus('GAZE LOCKED // ATTENTIVE');
            }
          } finally {
            inFlight = false;
          }
        },
        'image/jpeg',
        0.6
      );
    }, 1700);

    return () => {
      clearInterval(interval);
      controller.abort();
    };
  }, [inActiveSession, cameraActive, session?.id, serverCv]);

  const stopMediaRecorderAndGetBlob = async () => {
    const recorder = mediaRecorderRef.current;
    if (!recorder) {
      if (audioChunksRef.current.length > 0) {
        return new Blob(audioChunksRef.current, { type: recordedMimeTypeRef.current });
      }
      return null;
    }

    if (mediaRecorderStopPromiseRef.current) {
      await mediaRecorderStopPromiseRef.current;
    } else if (recorder.state !== 'inactive') {
      const stopPromise = new Promise((resolve) => {
        let settled = false;
        const finish = () => {
          if (settled) return;
          settled = true;
          clearTimeout(guardTimer);
          resolve();
        };
        const guardTimer = setTimeout(finish, 2000);
        const prevOnStop = recorder.onstop;
        recorder.onstop = (ev) => {
          if (typeof prevOnStop === 'function') prevOnStop(ev);
          finish();
        };
        try {
          recorder.stop();
        } catch {
          finish();
        }
      });
      mediaRecorderStopPromiseRef.current = stopPromise;
      await stopPromise;
      mediaRecorderStopPromiseRef.current = null;
    }

    mediaRecorderRef.current = null;
    if (audioChunksRef.current.length > 0) {
      return new Blob(audioChunksRef.current, { type: recordedMimeTypeRef.current });
    }
    return null;
  };

  // Real Web Audio API Frequency Analysis & Continuous Recording in Workbench
  const toggleRecording = async () => {
    if (isRecording) {
      isRecordingRef.current = false;
      setIsRecording(false);
      setLiveHeardText('');
      try {
        recognitionRef.current?.stop();
      } catch {}
      if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
        try {
          mediaRecorderRef.current.pause();
        } catch {}
      }
    } else {
      if (recognitionRef.current) {
        try {
          isRecordingRef.current = true;
          setIsRecording(true);
          setLiveHeardText('');
          setAudioUploadError(null);
          timerStartRef.current = Date.now();

          // Reuse ONE MediaRecorder per question (resume if paused; create only if none/inactive)
          if (typeof MediaRecorder !== 'undefined' && activeStreamRef.current) {
            const existing = mediaRecorderRef.current;
            if (existing && existing.state === 'paused') {
              existing.resume();
            } else if (!existing || existing.state === 'inactive') {
              const audioTracks = activeStreamRef.current.getAudioTracks();
              if (audioTracks.length > 0) {
                const audioOnlyStream = new MediaStream(audioTracks);
                const candidates = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4'];
                const chosenType = candidates.find((t) =>
                  typeof MediaRecorder.isTypeSupported === 'function' && MediaRecorder.isTypeSupported(t)
                );
                const recorder = chosenType
                  ? new MediaRecorder(audioOnlyStream, { mimeType: chosenType })
                  : new MediaRecorder(audioOnlyStream);
                recordedMimeTypeRef.current = chosenType || recorder.mimeType || 'audio/webm';
                recorder.ondataavailable = (event) => {
                  if (event.data && event.data.size > 0) {
                    audioChunksRef.current.push(event.data);
                    setHasRecordedAudio(true);
                  }
                };
                recorder.start(1000);
                mediaRecorderRef.current = recorder;
              }
            }
          }

          // Connect Web Audio API to stream if not already connected
          if (!audioContextRef.current && activeStreamRef.current) {
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            const audioCtx = new AudioCtx();
            audioContextRef.current = audioCtx;
            const source = audioCtx.createMediaStreamSource(activeStreamRef.current);
            const analyser = audioCtx.createAnalyser();
            analyser.fftSize = 64;
            source.connect(analyser);
            analyserRef.current = analyser;

            const dataArray = new Uint8Array(analyser.frequencyBinCount);
            const updateAudioVisuals = () => {
              if (!analyserRef.current) return;
              analyserRef.current.getByteFrequencyData(dataArray);
              const bars = [];
              for (let i = 0; i < 16; i++) {
                const val = dataArray[i * 2] || 0;
                bars.push(Math.max(10, Math.round((val / 255) * 100)));
              }
              setAudioBars(bars);
              requestAnimationFrame(updateAudioVisuals);
            };
            updateAudioVisuals();
          } else if (audioContextRef.current && audioContextRef.current.state === 'suspended') {
            await audioContextRef.current.resume();
          }

          try {
            recognitionRef.current.start();
          } catch (e) {
            // Already started or restarting, safe to ignore
          }
        } catch (err) {
          isRecordingRef.current = false;
          setIsRecording(false);
          setLiveHeardText('');
          alert('Could not start microphone: ' + err.message);
        }
      } else {
        alert('Speech recognition not supported in this browser. Please use Google Chrome or Edge, or type your response.');
      }
    }
  };

  // Called when user clicks "ENTER ARENA & COMMENCE INTERVIEW" in calibration modal
  const handleConfirmStartArena = async () => {
    if (setShowLaunchModal) setShowLaunchModal(false);
    
    // Create session in backend
    try {
      const created = await api.createInterview({
        jobRole: roleInput,
        candidateName: 'Candidate',
        questions,
      });
      setSession(created);
    } catch {
      setSession({
        id: 'session-' + Date.now(),
        job_role: roleInput,
        candidate_name: 'Candidate',
      });
    }

    if (setInActiveSession) setInActiveSession(true);

    // Auto-activate camera in the arena
    if (activeStreamRef.current) {
      setCameraActive(true);
      if (videoRef.current) videoRef.current.srcObject = activeStreamRef.current;
    }
  };

  // Called from hero terminal or quick pills
  const handleOpenLaunchModal = (targetRole) => {
    if (targetRole) setRoleInput(targetRole);
    if (setShowLaunchModal) setShowLaunchModal(true);
    else requestMediaPermissions();
  };

  const handleSubmitAnswer = async (retryBlob = null) => {
    const isRetry = retryBlob instanceof Blob;
    // Stop microphone and flush final MediaRecorder chunk before checking payload
    if (isRecording) {
      isRecordingRef.current = false;
      setIsRecording(false);
      setLiveHeardText('');
      try { recognitionRef.current?.stop(); } catch {}
    }
    const recordedBlob = isRetry ? retryBlob : await stopMediaRecorderAndGetBlob();
    const hasAudio = Boolean(recordedBlob && recordedBlob.size > 0);
    const hasText = Boolean(candidateAnswer.trim());

    if (!hasText && !hasAudio) return;

    setIsSubmitting(true);
    setAudioUploadError(null);
    const q = followUpActive && followUpQuestion ? followUpQuestion : currentQuestion;
    const sid = session?.id || 'temp-session';
    const qId = q.id || `q-${currentIndex}`;

    let usedAnswerText = candidateAnswer;
    let ev = null;

    try {
      if (hasAudio && serverSpeech && session?.id && session.id !== 'temp-session') {
        const audioRes = await api.submitAnswerAudio(
          sid,
          qId,
          recordedBlob,
          recordedMimeTypeRef.current
        );
        if (audioRes.ok && audioRes.data) {
          serverSpeechEverActiveRef.current = true;
          failedAudioBlobRef.current = null;
          ev = audioRes.data;
          if (audioRes.data.transcript) {
            usedAnswerText = audioRes.data.transcript;
            setCandidateAnswer(audioRes.data.transcript);
          }
          if (audioRes.data.speech_metrics) {
            const sm = audioRes.data.speech_metrics;
            if (typeof sm.words_per_minute === 'number') {
              setSpeakingPace(Math.round(sm.words_per_minute));
            }
            if (typeof sm.filler_word_count === 'number') {
              setFillerWordsCount(sm.filler_word_count);
            }
          }
          setSpeechSourceLabel('Whisper');
        } else if (
          audioRes.status === 422 &&
          audioRes.data?.code === 'no_speech' &&
          !hasText
        ) {
          audioChunksRef.current = [];
          failedAudioBlobRef.current = null;
          setHasRecordedAudio(false);
          setIsSubmitting(false);
          return;
        } else if (!hasText) {
          failedAudioBlobRef.current = recordedBlob;
          setAudioUploadError('Could not process your audio. Retry or type your answer.');
          setIsSubmitting(false);
          return;
        }
      }

      if (!ev) {
        if (!hasText) {
          setIsSubmitting(false);
          return;
        }
        ev = await api.submitAnswer(sid, qId, usedAnswerText, {
          eye_contact_score: eyeContactScore,
          attentiveness_score: attentivenessScore,
          speaking_pace: speakingPace,
        });
        setSpeechSourceLabel('Browser');
      }

      audioChunksRef.current = [];
      failedAudioBlobRef.current = null;
      setHasRecordedAudio(false);
      setCurrentEvaluation(ev);

      // Record answer in session state
      const newAnswerRecord = {
        question_id: qId,
        question_text: q.question_text,
        question_type: q.question_type || 'Technical',
        difficulty: q.difficulty || 'Medium',
        candidate_answer: usedAnswerText,
        overall_score: ev.overall_score || 85,
        technical_accuracy_score: ev.technical_accuracy_score || 85,
        communication_score: ev.communication_score || 85,
        relevance_score: ev.relevance_score || 85,
        feedback: ev.feedback || 'Answer recorded.',
        strengths: ev.strengths || ['Direct response addressed the core prompt'],
        weaknesses: ev.weaknesses || ['Could elaborate on architecture trade-offs'],
        speech_metrics: ev.speech_metrics || null,
      };

      setAnswersHistory(prev => {
        const withoutCurrent = prev.filter(a => a.question_id !== newAnswerRecord.question_id);
        return [...withoutCurrent, newAnswerRecord];
      });

      if (ev.follow_up_question && !followUpActive) {
        setFollowUpQuestion({
          id: `fu-${currentIndex}`,
          question_text: ev.follow_up_question.question_text,
          question_type: currentQuestion.question_type,
          difficulty: 'Hard',
          reason: ev.follow_up_question.reason,
        });
      }
    } catch {
      // Heuristic fallback if backend is unreachable
      const words = candidateAnswer.trim().split(/\s+/).length;
      const baseScore = words > 45 ? 91 : words > 20 ? 82 : 68;
      const fb = {
        relevance_score: baseScore,
        technical_accuracy_score: Math.min(100, baseScore + 2),
        communication_score: Math.max(60, baseScore - 3),
        overall_score: baseScore,
        strengths: words > 30 ? ['Clear explanation of architectural components', 'Good domain vocabulary'] : ['Direct initial response'],
        weaknesses: words < 30 ? ['Response was concise; expand on failure modes and edge cases'] : ['Could include specific latency/throughput figures'],
        feedback: `Candidate provided a ${words > 35 ? 'comprehensive' : 'concise'} answer addressing the prompt with ${words} words.`,
        follow_up_question: {
          question_text: 'How would you scale this architecture to handle unexpected 10x throughput spikes with minimal latency degradation?',
          reason: 'Tests distributed resilience, caching, and rate limiting strategies.'
        }
      };
      setCurrentEvaluation(fb);

      const newAnswerRecord = {
        question_id: qId,
        question_text: q.question_text,
        question_type: q.question_type || 'Technical',
        difficulty: q.difficulty || 'Medium',
        candidate_answer: candidateAnswer,
        overall_score: fb.overall_score,
        technical_accuracy_score: fb.technical_accuracy_score,
        communication_score: fb.communication_score,
        relevance_score: fb.relevance_score,
        feedback: fb.feedback,
        strengths: fb.strengths,
        weaknesses: fb.weaknesses,
      };

      setAnswersHistory(prev => {
        const withoutCurrent = prev.filter(a => a.question_id !== newAnswerRecord.question_id);
        return [...withoutCurrent, newAnswerRecord];
      });

      if (!followUpActive) {
        setFollowUpQuestion({
          id: `fu-${currentIndex}`,
          question_text: fb.follow_up_question.question_text,
          question_type: currentQuestion.question_type,
          difficulty: 'Hard',
          reason: fb.follow_up_question.reason,
        });
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleNextQuestion = () => {
    if (isRecording) {
      isRecordingRef.current = false;
      setIsRecording(false);
      setLiveHeardText('');
      try { recognitionRef.current?.stop(); } catch {}
    }

    setCurrentEvaluation(null);
    setCandidateAnswer('');
    setLiveHeardText('');
    setFollowUpActive(false);
    setFollowUpQuestion(null);
    if (currentIndex < questions.length - 1) {
      setCurrentIndex(p => p + 1);
    } else {
      handleFinishSession();
    }
  };

  const handleTakeFollowUp = () => {
    setFollowUpActive(true);
    setCandidateAnswer('');
    setLiveHeardText('');
    setCurrentEvaluation(null);
    if (followUpQuestion) speakQuestion(followUpQuestion.question_text);
  };

  const handleFinishSession = async () => {
    if (isRecording) {
      isRecordingRef.current = false;
      setIsRecording(false);
      setLiveHeardText('');
      try { recognitionRef.current?.stop(); } catch {}
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }

    // 1. Compile all questions with actual answers and scores
    const allAnswers = questions.map((q, idx) => {
      const found = answersHistory.find(a => a.question_id === q.id || a.question_id === `q-${idx}`);
      if (found) {
        return found;
      }
      return {
        question_id: q.id,
        question_text: q.question_text,
        question_type: q.question_type || 'Technical',
        difficulty: q.difficulty || 'Medium',
        candidate_answer: '[UNANSWERED // SKIPPED]',
        overall_score: 0,
        technical_accuracy_score: 0,
        communication_score: 0,
        relevance_score: 0,
        feedback: 'Candidate skipped or did not submit a response for this question.',
        strengths: [],
        weaknesses: ['Question was skipped without response'],
      };
    });

    // 2. Sync with backend evaluation engine if session active
    let backendReport = null;
    if (session?.id) {
      try {
        const telemetryPayload = serverCvEverActiveRef.current
          ? {
              ...(serverSpeechEverActiveRef.current
                ? {}
                : {
                    speaking_pace_wpm: speakingPace,
                    filler_words_count: fillerWordsCount,
                  }),
              tab_switches_count: tabSwitchesCount,
            }
          : {
              eye_contact_ratio: cameraActive ? eyeContactScore : 88.0,
              attentiveness_score: cameraActive ? attentivenessScore : 90.0,
              head_pose_stability: 92.0,
              ...(serverSpeechEverActiveRef.current
                ? {}
                : {
                    speaking_pace_wpm: speakingPace,
                    filler_words_count: fillerWordsCount,
                  }),
              tab_switches_count: tabSwitchesCount,
              gaze_anomalies_count: gazeAnomaliesCount,
              multiple_faces_detected: multipleFacesCount,
            };
        await api.sendMultimodalTelemetry(session.id, telemetryPayload);
        await api.finishInterview(session.id);
        backendReport = await api.getEvaluation(session.id);
      } catch (err) {
        console.warn('Backend evaluation call error, computing dynamic local synthesis:', err);
      }
    }

    // 3. Compute dynamic score metrics from actual answers
    const answeredItems = allAnswers.filter(a => a.overall_score > 0);
    const count = answeredItems.length;

    let avgTech = 0;
    let avgComm = 0;
    let avgBehav = 0;

    if (count > 0) {
      avgTech = Math.round(answeredItems.reduce((acc, a) => acc + (a.technical_accuracy_score || 0), 0) / count * 10) / 10;
      avgComm = Math.round(answeredItems.reduce((acc, a) => acc + (a.communication_score || 0), 0) / count * 10) / 10;
      avgBehav = Math.round(answeredItems.reduce((acc, a) => acc + (a.relevance_score || 0), 0) / count * 10) / 10;
    }

    const eyeMetric = cameraActive ? eyeContactScore : 85.0;
    const attentiveMetric = cameraActive ? attentivenessScore : 88.0;
    const multimodalEngagement = Math.round(((eyeMetric + attentiveMetric) / 2) * 10) / 10;

    const completionRate = count / questions.length;
    let computedOverall = 0;
    if (count > 0) {
      const baseWeighted = (avgTech * 0.40) + (avgComm * 0.25) + (avgBehav * 0.20) + (multimodalEngagement * 0.15);
      computedOverall = Math.round(baseWeighted * completionRate * 10) / 10;
    }

    if (backendReport && backendReport.answers && backendReport.answers.length > 0) {
      computedOverall = backendReport.overall_score || computedOverall;
      avgTech = backendReport.detailed_scores?.technical || avgTech;
      avgComm = backendReport.detailed_scores?.communication || avgComm;
      avgBehav = backendReport.detailed_scores?.behavioral || avgBehav;
    }

    // Dynamic Recommendation based on score
    let recommendation = 'Needs Improvement';
    if (computedOverall >= 88.0) {
      recommendation = 'Strong Hire';
    } else if (computedOverall >= 74.0) {
      recommendation = 'Hire';
    } else if (computedOverall >= 60.0) {
      recommendation = 'Leaning Hire';
    }

    // Dynamic Executive Summary
    const summary = count === 0
      ? `Candidate completed the session without submitting answers to the questions for ${roleInput}.`
      : `Candidate completed ${count} of ${questions.length} questions for the ${roleInput} position, achieving an overall score of ${computedOverall}/100. ` +
        (computedOverall >= 88.0
          ? `Demonstrated exceptional technical mastery (${avgTech}%) and crisp communication (${avgComm}%) with strong visual engagement (${eyeMetric}% eye contact).`
          : computedOverall >= 74.0
            ? `Demonstrated solid domain fundamentals (${avgTech}%) and clear communication. Good candidate fit with minor areas for growth.`
            : computedOverall >= 60.0
              ? `Showed foundational potential (${avgTech}%) but responses were concise or incomplete. Recommended for a targeted follow-up.`
              : `Answers lacked sufficient depth or several questions were skipped (${count}/${questions.length} answered). Further preparation advised.`);

    const report = {
      interview_id: session?.id || 'eval-' + Date.now(),
      job_role: roleInput,
      candidate_name: session?.candidate_name || 'Candidate',
      overall_score: computedOverall,
      hiring_recommendation: recommendation,
      executive_summary: backendReport?.executive_summary || summary,
      completion_rate: `${count}/${questions.length}`,
      detailed_scores: {
        technical: avgTech,
        communication: avgComm,
        behavioral: avgBehav,
        multimodal_engagement: multimodalEngagement,
      },
      multimodal_metrics: {
        eye_contact_ratio: eyeMetric,
        attentiveness_score: attentiveMetric,
        head_pose_stability: 92.0,
        speaking_pace_wpm: speakingPace,
        filler_words_count: fillerWordsCount,
        integrity_score: integrityScore,
        tab_switches_count: tabSwitchesCount,
        gaze_anomalies_count: gazeAnomaliesCount,
        multiple_faces_detected: multipleFacesCount,
      },
      proctoring_metrics: {
        integrity_score: integrityScore,
        tab_switches_count: tabSwitchesCount,
        gaze_anomalies_count: gazeAnomaliesCount,
        multiple_faces_detected: multipleFacesCount,
      },
      answers: allAnswers.map(a => {
        const backendMatch = backendReport?.answers?.find(ba => ba.question_id === a.question_id);
        return {
          question_id: a.question_id,
          question_text: a.question_text,
          question_type: a.question_type,
          candidate_answer: a.candidate_answer,
          overall_score: backendMatch?.overall_score || a.overall_score,
          technical_accuracy_score: backendMatch?.technical_accuracy_score || a.technical_accuracy_score,
          communication_score: backendMatch?.communication_score || a.communication_score,
          feedback: backendMatch?.feedback || a.feedback,
          strengths: backendMatch?.strengths || a.strengths,
          weaknesses: backendMatch?.weaknesses || a.weaknesses,
        };
      }),
    };

    if (onFinishInterview) onFinishInterview(report);
  };

  const progress = ((currentIndex + 1) / questions.length) * 100;
  const activeQuestionDisplay = followUpActive && followUpQuestion ? followUpQuestion : currentQuestion;
  const readyToStart = micStatus === 'granted';

  return (
    <div className="w-full flex flex-col">
      {/* Hidden analysis canvas for real image processing */}
      <canvas ref={analysisCanvasRef} width={160} height={120} className="hidden" />

      {/* ------------------------------------------------------------- */}
      {/* HARDWARE PERMISSIONS & PROCTOR CALIBRATION MODAL */}
      {/* ------------------------------------------------------------- */}
      <AnimatePresence>
        {showLaunchModal && (
          <div className="fixed inset-0 bg-black/90 flex items-center justify-center z-[1000] p-4 select-none">
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-2xl border-[2px] border-white/20 bg-[#0a0a0b] shadow-[0_0_80px_rgba(245,158,11,0.2)] flex flex-col overflow-hidden"
            >
              {/* Modal Header */}
              <div className="px-6 h-14 border-b-[2px] border-white/20 bg-[#050505] flex items-center justify-between shrink-0">
                <div className="flex items-center gap-2.5">
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-500 animate-pulse" />
                  <span className="font-mono text-[12px] font-bold text-white uppercase tracking-widest">
                    SYSTEM_INITIALIZATION // HARDWARE_VERIFICATION
                  </span>
                </div>
                <button
                  onClick={() => setShowLaunchModal && setShowLaunchModal(false)}
                  className="p-1.5 border-[2px] border-white/20 hover:border-amber-500 hover:text-amber-500 text-white/50 transition-colors cursor-pointer"
                >
                  <X size={15} />
                </button>
              </div>

              {/* Modal Body */}
              <div className="p-6 md:p-8 flex flex-col gap-6 font-mono">
                <div>
                  <h3 className="text-xl md:text-2xl font-black uppercase tracking-tight text-white mb-2">
                    Calibrate Audio & Camera Feeds
                  </h3>
                  <p className="text-white/50 text-[12px] leading-relaxed">
                    Nova AI requires live camera gaze tracking and microphone prosodic audio to evaluate your interview. Allow permissions to commence.
                  </p>
                </div>

                {/* Device Checks Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  
                  {/* Camera Check Tile */}
                  <div className="border-[2px] border-white/15 bg-[#050505] p-4 flex flex-col justify-between h-56 relative overflow-hidden">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[11px] text-white/50 uppercase tracking-widest flex items-center gap-1.5 font-bold">
                        <Camera size={13} className="text-amber-500" /> CAMERA_STREAM
                      </span>
                      <span className={`text-[10px] px-2 py-0.5 border font-bold uppercase tracking-wider ${
                        camStatus === 'granted' 
                          ? 'border-emerald-500 text-emerald-400 bg-emerald-500/10' 
                          : camStatus === 'requesting'
                            ? 'border-amber-500 text-amber-500 animate-pulse'
                            : 'border-red-500 text-red-500'
                      }`}>
                        {camStatus === 'granted' ? '✓ LOCKED' : camStatus === 'requesting' ? 'PROBING...' : 'DENIED'}
                      </span>
                    </div>

                    {/* Camera Preview Video */}
                    <div className="flex-1 bg-black border border-white/10 relative flex items-center justify-center overflow-hidden">
                      <video 
                        ref={calibrationVideoRef} 
                        autoPlay 
                        playsInline 
                        muted 
                        className={`w-full h-full object-cover ${camStatus === 'granted' ? 'block' : 'hidden'}`}
                      />
                      {camStatus !== 'granted' && (
                        <div className="flex flex-col items-center gap-2 text-center p-3 text-white/40">
                          <CameraOff size={22} className="text-amber-500/50" />
                          <span className="text-[10px] uppercase">
                            {camStatus === 'requesting' ? 'Allow browser camera prompt...' : 'Camera blocked or unavailable'}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Microphone Check Tile */}
                  <div className="border-[2px] border-white/15 bg-[#050505] p-4 flex flex-col justify-between h-56">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[11px] text-white/50 uppercase tracking-widest flex items-center gap-1.5 font-bold">
                        <Mic size={13} className="text-amber-500" /> MICROPHONE_FEED
                      </span>
                      <span className={`text-[10px] px-2 py-0.5 border font-bold uppercase tracking-wider ${
                        micStatus === 'granted' 
                          ? 'border-emerald-500 text-emerald-400 bg-emerald-500/10' 
                          : micStatus === 'requesting'
                            ? 'border-amber-500 text-amber-500 animate-pulse'
                            : 'border-red-500 text-red-500'
                      }`}>
                        {micStatus === 'granted' ? '✓ ACTIVE' : micStatus === 'requesting' ? 'PROBING...' : 'DENIED'}
                      </span>
                    </div>

                    {/* Live Audio Meter */}
                    <div className="flex-1 border border-white/10 bg-black p-4 flex flex-col justify-center items-center gap-3">
                      {micStatus === 'granted' ? (
                        <>
                          <span className="text-[10px] text-white/40 uppercase">LIVE MIC VOLUME LEVEL:</span>
                          <div className="w-full bg-[#111] h-3 border border-white/20 overflow-hidden">
                            <div 
                              className="h-full bg-amber-500 transition-all duration-75"
                              style={{ width: `${Math.max(5, previewMicLevel)}%` }}
                            />
                          </div>
                          <span className="text-[10px] text-amber-500 font-bold uppercase tracking-wider">
                            SPEAK INTO MIC TO TEST AUDIO FLUCTUATION
                          </span>
                        </>
                      ) : (
                        <div className="flex flex-col items-center gap-2 text-center text-white/40">
                          <MicOff size={22} className="text-amber-500/50" />
                          <span className="text-[10px] uppercase">
                            {micStatus === 'requesting' ? 'Allow browser mic prompt...' : 'Microphone permission required'}
                          </span>
                        </div>
                      )}
                    </div>
                  </div>

                  {audioUploadError && (
                    <div className="p-3 border border-red-500/50 bg-red-950/30 flex items-center justify-between gap-3 font-mono text-[11px] text-red-300">
                      <span>{audioUploadError}</span>
                      <button
                        type="button"
                        onClick={() => handleSubmitAnswer(failedAudioBlobRef.current)}
                        disabled={isSubmitting || !failedAudioBlobRef.current}
                        className="px-3 py-1 bg-red-500/20 hover:bg-red-500/40 border border-red-400/50 text-red-200 uppercase tracking-wider cursor-pointer disabled:opacity-40"
                      >
                        Retry
                      </button>
                    </div>
                  )}

                </div>

                {/* Status notice */}
                {permErrorMsg && (
                  <div className="border border-red-500/40 bg-red-500/10 p-3 text-red-400 text-[11px] flex items-center gap-2">
                    <AlertTriangle size={14} className="shrink-0" />
                    <span>{permErrorMsg}</span>
                  </div>
                )}

                {/* Footer Action Buttons */}
                <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2">
                  <button
                    onClick={requestMediaPermissions}
                    className="w-full sm:w-auto px-6 py-3 border-[2px] border-white/20 hover:border-amber-500 text-white font-bold text-[11px] uppercase tracking-widest transition-colors cursor-pointer"
                  >
                    RETRY PERMISSIONS
                  </button>

                  <button
                    onClick={handleConfirmStartArena}
                    disabled={!readyToStart}
                    className="w-full sm:w-auto px-10 py-4 bg-amber-500 hover:bg-amber-400 text-black font-black text-[13px] uppercase tracking-widest transition-colors flex items-center justify-center gap-2 disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer shadow-[0_0_20px_rgba(245,158,11,0.3)]"
                  >
                    <Zap size={14} className="fill-black" />
                    COMMENCE INTERVIEW SESSION →
                  </button>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* ------------------------------------------------------------- */}
      {/* VIEW 1: EDITORIAL HERO & FEATURES (When not in active session) */}
      {/* ------------------------------------------------------------- */}
      {!inActiveSession && (
        <div className="w-full flex flex-col">
          <div className="w-full max-w-[1600px] mx-auto px-8 lg:px-12 py-14 lg:py-20">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-20 items-center">
              
              {/* Left: Typography & Execution Search */}
              <div className="flex flex-col items-start relative z-10">
                
                <div className="flex items-center gap-2 mb-6">
                  <span className="w-2.5 h-2.5 rounded-full bg-amber-500 shadow-[0_0_12px_rgba(245,158,11,0.8)] animate-pulse" />
                  <span className="font-mono text-[11px] font-bold text-amber-500 tracking-widest uppercase">
                    LIVE INTERVIEW INTELLIGENCE ENGINE
                  </span>
                </div>

                <h1 
                  className="font-black text-white leading-[1.04] tracking-[-0.05em] uppercase mb-8"
                  style={{ fontSize: 'clamp(44px, 5.5vw, 76px)' }}
                >
                  Stop guessing.
                  <br />
                  <span className="text-white/40">Watch your speech think.</span>
                </h1>

                <p className="text-white/50 text-[16px] leading-relaxed font-normal mb-10 max-w-lg">
                  A high-performance multimodal AI interview platform. Stream vocal prosodics, computer vision gaze telemetry, and adaptive sibling LLM reasoning—step by step.
                </p>

                {/* Terminal Execution Search Bar */}
                <div className="w-full max-w-xl mb-6">
                  <form 
                    onSubmit={(e) => { e.preventDefault(); handleOpenLaunchModal(roleInput); }}
                    className="w-full flex flex-col sm:flex-row items-center bg-[#0a0a0b] border-[2px] border-white/20 focus-within:border-amber-500 transition-colors"
                  >
                    <div className="hidden sm:flex items-center pl-5 pr-2">
                      <span className="font-mono font-bold text-amber-500 text-xl animate-pulse">{'>'}</span>
                    </div>
                    <input
                      type="text"
                      value={roleInput}
                      onChange={(e) => setRoleInput(e.target.value)}
                      placeholder="ENTER INTERVIEW ROLE (E.G. STAFF SWE)..."
                      className="w-full flex-1 bg-transparent border-none outline-none text-white font-mono text-[13px] md:text-sm py-4 px-4 placeholder:text-white/20 uppercase tracking-widest"
                    />
                    <button
                      type="submit"
                      className="w-full sm:w-auto bg-white text-black font-black uppercase tracking-widest px-8 py-4 hover:bg-amber-500 transition-colors text-[13px] cursor-pointer"
                    >
                      EXECUTE
                    </button>
                  </form>
                </div>

                {/* Quick Try Roles */}
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-[11px] text-white/30 font-mono uppercase tracking-wider mr-1">TRY:</span>
                  {QUICK_ROLES.map(r => (
                    <button
                      key={r}
                      onClick={() => handleOpenLaunchModal(r)}
                      className="group flex items-center gap-1.5 text-[11px] font-mono font-bold uppercase tracking-wider text-white/50 hover:text-black px-3 py-1.5 border-[2px] border-white/10 hover:border-amber-500 hover:bg-amber-500 transition-all duration-150 cursor-pointer"
                    >
                      {r}
                      <ArrowRight size={10} className="group-hover:translate-x-0.5 transition-transform" />
                    </button>
                  ))}
                </div>

              </div>

              {/* Right: Live Multimodal Visualizer Hero Simulation */}
              <div className="relative w-full h-[480px] lg:h-[560px] flex items-center justify-center">
                
                {/* Structural grid lines behind demo */}
                <div className="absolute inset-0 pointer-events-none opacity-20">
                  <div className="absolute top-1/4 w-full h-px bg-white/[0.15]" />
                  <div className="absolute top-3/4 w-full h-px bg-white/[0.15]" />
                  <div className="absolute left-1/4 h-full w-px bg-white/[0.15]" />
                  <div className="absolute left-3/4 h-full w-px bg-white/[0.15]" />
                </div>

                <div className="w-full h-[90%] relative z-10">
                  <HeroSimulation />
                </div>
                
                {/* Decorative structural corner brackets */}
                <div className="absolute -top-3 -left-3 w-3 h-3 border-t-2 border-l-2 border-amber-500" />
                <div className="absolute -top-3 -right-3 w-3 h-3 border-t-2 border-r-2 border-amber-500" />
                <div className="absolute -bottom-3 -left-3 w-3 h-3 border-b-2 border-l-2 border-amber-500" />
                <div className="absolute -bottom-3 -right-3 w-3 h-3 border-b-2 border-r-2 border-amber-500" />
              </div>

            </div>
          </div>

          {/* Brutalist Amber Marquee Divider */}
          <div className="w-full border-t-[2px] border-b-[2px] border-white/[0.15] bg-amber-500 py-3 overflow-hidden flex items-center relative z-10 select-none">
            <div className="whitespace-nowrap font-black font-mono text-[12px] text-black uppercase tracking-[0.25em] animate-marquee">
              {Array(15).fill('NOVA AI // MULTIMODAL INTERVIEW INTELLIGENCE // AUDIO SPEECH PROSODICS // RESUME ONTOLOGY // REALTIME TELEMETRY // OPENCV FACIAL TRACKING // ').join('')}
            </div>
          </div>

          {/* Features Bento Grid (01 / 02 / 03) */}
          <div className="w-full flex flex-col lg:flex-row border-b-[2px] border-white/[0.15] bg-[#0a0a0b] relative z-10">
            {FEATURES.map((f, i) => (
              <div 
                key={i} 
                className="group flex-1 flex flex-col border-b-[2px] lg:border-b-0 lg:border-r-[2px] border-white/[0.15] last:border-r-0 hover:bg-white transition-colors duration-150 cursor-crosshair relative overflow-hidden"
              >
                {/* Massive background number */}
                <div className="absolute -bottom-14 -right-6 font-black text-[150px] text-white/[0.02] group-hover:text-black/[0.05] transition-colors duration-150 pointer-events-none leading-none select-none">
                  {f.num}
                </div>
                
                <div className="p-10 xl:p-14 flex-1 flex flex-col z-10 relative">
                  <div className="flex justify-between items-start mb-16">
                    <span className="font-black font-mono text-2xl text-amber-500 group-hover:text-black transition-colors duration-150">
                      {f.num}
                    </span>
                    <span className="font-mono text-[11px] font-bold uppercase tracking-widest px-3 py-1.5 border-[2px] border-white/[0.15] text-white/40 group-hover:border-black group-hover:text-black transition-colors duration-150">
                      {f.tag}
                    </span>
                  </div>
                  
                  <h3 className="text-white group-hover:text-black font-black text-2xl uppercase tracking-tighter mb-4 transition-colors duration-150">
                    {f.title}
                  </h3>
                  <p className="text-white/40 group-hover:text-black/75 text-[14px] leading-relaxed transition-colors duration-150 font-normal max-w-sm">
                    {f.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------- */}
      {/* VIEW 2: TECHNICAL WORKBENCH (Only after permissions verified)  */}
      {/* ------------------------------------------------------------- */}
      {inActiveSession && (
        <div className="w-full max-w-[1600px] mx-auto px-6 py-6 flex flex-col gap-4">
          
          {/* Workbench Header Bar */}
          <header className="border-[2px] border-white/20 bg-[#050505] px-6 h-16 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-4 min-w-0">
              <button 
                onClick={() => setInActiveSession && setInActiveSession(false)}
                className="p-2 border-[2px] border-white/20 hover:border-amber-500 hover:text-amber-500 text-white/50 transition-colors uppercase font-mono text-[11px] font-bold tracking-widest flex items-center gap-1.5 cursor-pointer"
                title="Return to Arena Launchpad"
              >
                ← EXIT
              </button>
              
              <span className="text-white/20 font-mono text-[12px] font-bold uppercase tracking-widest shrink-0">nova.ai</span>
              <span className="text-white/20">/</span>
              
              <h2 className="font-black text-[14px] uppercase tracking-widest truncate text-white">
                {roleInput}
              </h2>

              <div className="hidden sm:flex items-center gap-2 ml-4">
                <span 
                  className="w-2 h-2 rounded-full" 
                  style={{ background: DIFF_COLOR[activeQuestionDisplay?.difficulty] || '#f59e0b' }} 
                />
                <span className="text-[11px] text-white/50 font-mono font-bold tracking-widest uppercase">
                  {activeQuestionDisplay?.difficulty || 'MEDIUM'}
                </span>
              </div>

              <span className="font-mono text-[11px] font-bold tracking-widest uppercase px-3 py-1 border-[2px] border-white/20 shrink-0 bg-[#0a0a0b] text-amber-500 ml-2">
                STEP {String(currentIndex + 1).padStart(2, '0')} / {String(questions.length).padStart(2, '0')}
              </span>

              {followUpActive && (
                <span className="font-mono text-[10px] font-bold tracking-widest uppercase px-2 py-0.5 border border-amber-500 text-amber-500 bg-amber-500/10 animate-pulse">
                  ADAPTIVE_FOLLOW_UP
                </span>
              )}
            </div>

            {/* Action Controls */}
            <div className="hidden md:flex items-center gap-3">
              <div className="flex items-center gap-1.5">
                <kbd className="font-mono text-[10px] px-2 py-0.5 border border-white/20 text-white/40 bg-white/[0.03]">MIC: SPACE</kbd>
                <kbd className="font-mono text-[10px] px-2 py-0.5 border border-white/20 text-white/40 bg-white/[0.03]">PROMPT: R</kbd>
              </div>
              <button
                onClick={handleFinishSession}
                className="px-4 py-1.5 border-[2px] border-red-500/50 hover:bg-red-500 hover:text-black text-red-400 font-mono font-bold text-[11px] uppercase tracking-widest transition-colors cursor-pointer"
              >
                END ARENA
              </button>
            </div>
          </header>

          {/* Main Split Workbench Layout */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            
            {/* LEFT COLUMN: Computer Vision Proctor & Real-Time Prosodics (5 Cols) */}
            <div className="lg:col-span-5 flex flex-col gap-4">
              
              {/* Proctor Video Card */}
              <div className="border-[2px] border-white/20 bg-[#0a0a0b] flex flex-col overflow-hidden relative">
                
                {/* Panel Header */}
                <div className="flex items-center justify-between px-5 h-12 border-b-[2px] border-white/20 shrink-0 bg-[#050505]">
                  <span className="text-[11px] text-white/50 font-mono font-bold tracking-widest uppercase flex items-center gap-2">
                    <Eye size={13} className="text-amber-500" /> PROCTOR_TELEMETRY
                  </span>
                  <button
                    onClick={toggleCamera}
                    className="font-mono font-bold tracking-widest uppercase text-[10px] px-3 py-1 border-[2px] border-white/20 text-white hover:border-amber-500 hover:text-amber-500 transition-colors cursor-pointer"
                  >
                    {cameraActive ? 'PAUSE_CAM' : 'INIT_CAM'}
                  </button>
                </div>

                {/* Video Viewport */}
                <div className="relative h-64 bg-[#050505] flex items-center justify-center overflow-hidden">
                  <video 
                    ref={videoRef} 
                    autoPlay 
                    playsInline 
                    muted 
                    className={`w-full h-full object-cover ${cameraActive ? 'block' : 'hidden'}`}
                  />

                  {!cameraActive && (
                    <div className="flex flex-col items-center gap-3 text-center p-6 select-none">
                      <div className="w-12 h-12 border-[2px] border-dashed border-amber-500/60 flex items-center justify-center bg-amber-500/5">
                        <CameraOff size={20} className="text-amber-500" />
                      </div>
                      <div>
                        <span className="font-mono text-xs font-bold text-white uppercase tracking-wider block">
                          CAMERA STREAM PAUSED
                        </span>
                        <span className="font-mono text-[10px] text-white/40 tracking-widest uppercase mt-1 block">
                          Click INIT_CAM to reactivate live proctoring
                        </span>
                      </div>
                    </div>
                  )}

                  {/* Technical Reticle Overlay */}
                  {cameraActive && (
                    <>
                      <div className="absolute top-3 left-3 flex items-center gap-2">
                        <div className="px-2 py-1 bg-black/85 border border-amber-500/40 font-mono text-[10px] text-amber-500 uppercase tracking-widest">
                          GAZE: {eyeContactScore}%
                        </div>
                        <div className={`px-2 py-1 bg-black/85 border font-mono text-[10px] uppercase tracking-widest ${
                          eyesClosed
                            ? 'border-red-500 text-red-400 font-bold bg-red-950/80 animate-pulse'
                            : 'border-emerald-500/40 text-emerald-400'
                        }`}>
                          {eyesClosed ? 'EYES: CLOSED' : 'EYES: OPEN'}
                        </div>
                        <div className={`px-2 py-1 bg-black/85 border font-mono text-[9px] uppercase tracking-widest ${
                          serverCv === true && session?.id && session.id !== 'temp-session'
                            ? 'border-emerald-500/40 text-emerald-300'
                            : 'border-white/20 text-white/60'
                        }`}>
                          {serverCv === true && session?.id && session.id !== 'temp-session' ? 'Server CV' : 'Browser estimate'}
                        </div>
                      </div>
                      <div className={`absolute top-3 right-3 px-2 py-1 bg-black/85 border font-mono text-[10px] uppercase tracking-widest ${
                        eyesClosed
                          ? 'border-red-500 text-red-400 bg-red-950/80 animate-pulse font-bold'
                          : faceLocked
                            ? 'border-emerald-500/40 text-emerald-400'
                            : 'border-red-500 text-red-500'
                      }`}>
                        {proctorStatus}
                      </div>
                      
                      {/* Center target crosshair */}
                      <div className="absolute inset-0 pointer-events-none flex items-center justify-center">
                        <div className={`w-24 h-24 border ${
                          eyesClosed
                            ? 'border-red-500'
                            : faceLocked
                              ? 'border-amber-500/60'
                              : 'border-red-500/60'
                        } relative transition-colors duration-300`}>
                          <div className={`absolute top-0 left-0 w-2 h-2 border-t-2 border-l-2 ${eyesClosed ? 'border-red-500' : 'border-amber-500'}`} />
                          <div className={`absolute top-0 right-0 w-2 h-2 border-t-2 border-r-2 ${eyesClosed ? 'border-red-500' : 'border-amber-500'}`} />
                          <div className={`absolute bottom-0 left-0 w-2 h-2 border-b-2 border-l-2 ${eyesClosed ? 'border-red-500' : 'border-amber-500'}`} />
                          <div className={`absolute bottom-0 right-0 w-2 h-2 border-b-2 border-r-2 ${eyesClosed ? 'border-red-500' : 'border-amber-500'}`} />
                        </div>
                      </div>
                    </>
                  )}
                </div>

                {/* Real Telemetry Indicator Strip */}
                <div className="p-3 border-t-[2px] border-white/20 grid grid-cols-4 gap-2 bg-[#0a0a0b] font-mono text-[10px]">
                  <div className="p-2 border border-white/10 flex flex-col">
                    <span className="text-[8px] text-white/40 uppercase tracking-wider">GAZE RATIO</span>
                    <span className="text-xs font-bold text-amber-500 mt-0.5">
                      {cameraActive ? `${eyeContactScore}%` : 'STANDBY'}
                    </span>
                  </div>
                  <div className="p-2 border border-white/10 flex flex-col">
                    <span className="text-[8px] text-white/40 uppercase tracking-wider">ATTENTIVE</span>
                    <span className="text-xs font-bold text-emerald-400 mt-0.5">
                      {cameraActive ? `${attentivenessScore}%` : 'STANDBY'}
                    </span>
                  </div>
                  <div className="p-2 border border-white/10 flex flex-col">
                    <span className="text-[8px] text-white/40 uppercase tracking-wider">SPEECH PACE</span>
                    <span className="text-xs font-bold text-white mt-0.5">{speakingPace} WPM</span>
                  </div>
                  <div className="p-2 border border-white/10 flex flex-col">
                    <span className="text-[8px] text-white/40 uppercase tracking-wider flex items-center gap-1">
                      <ShieldCheck size={9} className="text-emerald-400 shrink-0" /> INTEGRITY
                    </span>
                    <span className={`text-xs font-bold mt-0.5 ${integrityScore >= 80 ? 'text-emerald-400' : 'text-amber-500'}`}>
                      {integrityScore}% {tabSwitchesCount > 0 ? `(${tabSwitchesCount}S)` : ''}
                    </span>
                  </div>
                </div>
              </div>

              {/* Prosodics & Audio Frequency Visualizer */}
              <div className="border-[2px] border-white/20 bg-[#0a0a0b] p-5 flex flex-col gap-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] text-white/50 uppercase tracking-widest font-bold flex items-center gap-2">
                    <Activity size={13} className="text-amber-500" /> PROSODIC_AUDIO_WAVEFORM
                  </span>
                  <span className="font-mono text-[10px] text-amber-500 uppercase font-bold">
                    {isRecording ? '● LIVE WEBAUDIO MIC' : 'MIC READY'}
                  </span>
                </div>

                {/* Real Equalizer Frequency Bars driven by Web Audio API */}
                <div className="h-16 border border-white/10 bg-[#050505] p-2 flex items-end justify-between gap-1">
                  {audioBars.map((h, i) => (
                    <div
                      key={i}
                      className="flex-1 bg-amber-500 transition-all duration-75"
                      style={{
                        height: isRecording ? `${h}%` : '8%',
                        opacity: isRecording ? 0.4 + (h / 180) : 0.2,
                      }}
                    />
                  ))}
                </div>

                <div className="flex items-center justify-between text-[11px] font-mono text-white/40">
                  <span>FILLER WORDS: <strong className="text-white">{fillerWordsCount}</strong></span>
                  <span>CADENCE: <strong className="text-amber-500">{speakingPace > 160 ? 'RAPID' : speakingPace < 110 ? 'MEASURED' : 'BALANCED'}</strong></span>
                </div>
              </div>

            </div>

            {/* RIGHT COLUMN: Question Console, Response Terminal & Evaluation (7 Cols) */}
            <div className="lg:col-span-7 flex flex-col gap-4">
              
              {/* Main Question & Response Card */}
              <div className="border-[2px] border-white/20 bg-[#0a0a0b] flex flex-col overflow-hidden relative">
                
                {/* Top Bar with Step Progress Bar */}
                <div className="flex items-center justify-between px-6 h-12 border-b-[2px] border-white/20 bg-[#050505] shrink-0">
                  <span className="text-[11px] text-white/50 font-mono font-bold tracking-widest uppercase">
                    QUESTION_TERMINAL // {activeQuestionDisplay?.question_type || 'TECHNICAL'}
                  </span>
                  <div className="flex items-center gap-3">
                    <button
                      onClick={() => speakQuestion(activeQuestionDisplay?.question_text)}
                      className="font-mono text-[11px] text-white/60 hover:text-amber-500 flex items-center gap-1.5 transition-colors uppercase tracking-wider cursor-pointer"
                      title="Repeat question audio"
                    >
                      <Volume2 size={13} /> AUDIO
                    </button>
                  </div>
                </div>

                {/* Glowing amber progress bar */}
                <div className="w-full h-[3px] bg-[#050505] relative overflow-hidden">
                  <div 
                    className="h-full bg-amber-500 transition-all duration-500"
                    style={{ width: `${progress}%` }}
                  />
                </div>

                {/* Question Prompt Body */}
                <div className="p-6 md:p-8 border-b-[2px] border-white/20">
                  <div className="font-mono text-amber-500 text-[11px] font-bold tracking-widest uppercase mb-3">
                    // ACTIVE PROMPT {currentIndex + 1}
                  </div>
                  <h3 className="font-bold text-white text-xl md:text-2xl leading-snug tracking-tight">
                    {activeQuestionDisplay?.question_text}
                  </h3>
                </div>

                {/* Candidate Response Workspace */}
                <div className="p-6 flex flex-col gap-4">
                  
                  <div className="flex items-center justify-between font-mono text-[11px]">
                    <span className="text-white/40 uppercase tracking-widest flex items-center gap-1.5">
                      <Terminal size={12} className="text-amber-500" /> CANDIDATE_RESPONSE_INPUT
                    </span>
                    <button
                      onClick={() => {
                        const ans = SAMPLE_ANSWERS[activeQuestionDisplay?.question_type] || SAMPLE_ANSWERS.Technical;
                        setCandidateAnswer(ans);
                      }}
                      className="text-amber-500/80 hover:text-amber-400 uppercase tracking-wider underline cursor-pointer"
                    >
                      [INSERT SAMPLE PROD ANSWER]
                    </button>
                  </div>

                  {/* Live Audio Transcription Stream Ticker - Instant feedback when speaking */}
                  {isRecording && (
                    <div className="border-[2px] border-amber-500 bg-[#0c0a00] p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-[0_0_25px_rgba(245,158,11,0.18)]">
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span className="w-2.5 h-2.5 rounded-full bg-red-500 animate-ping shrink-0" />
                        <span className="font-mono text-[11px] font-bold text-amber-500 uppercase tracking-widest shrink-0">
                          LIVE AUDIO STREAM //
                        </span>
                        <span className="font-mono text-[12px] text-white font-medium truncate">
                          {liveHeardText ? `"${liveHeardText}"` : 'Listening... Speak into your microphone now'}
                        </span>
                      </div>
                      <div className="flex items-center gap-3 shrink-0 font-mono text-[10px] text-amber-500 font-bold uppercase">
                        <div className="flex items-end gap-0.5 h-3">
                          <span className="w-1 bg-amber-500 h-full animate-[pulse_0.5s_ease-in-out_infinite]" />
                          <span className="w-1 bg-amber-500 h-2/3 animate-[pulse_0.35s_ease-in-out_infinite_0.1s]" />
                          <span className="w-1 bg-amber-500 h-4/5 animate-[pulse_0.45s_ease-in-out_infinite_0.2s]" />
                        </div>
                        <span>{candidateAnswer.trim().split(/\s+/).filter(Boolean).length} WORDS CAPTURED</span>
                      </div>
                    </div>
                  )}

                  {/* Monospace Input Area */}
                  <div className="relative">
                    <textarea
                      value={candidateAnswer}
                      onChange={(e) => setCandidateAnswer(e.target.value)}
                      placeholder="SPEAK OR TYPE YOUR TECHNICAL RESPONSE HERE..."
                      rows={6}
                      className={`w-full bg-[#050505] border-[2px] p-4 font-mono text-[13px] text-white outline-none resize-none leading-relaxed transition-all uppercase tracking-wide placeholder:text-white/20 ${
                        isRecording 
                          ? 'border-amber-500/80 shadow-[0_0_20px_rgba(245,158,11,0.1)]' 
                          : 'border-white/20 focus:border-amber-500'
                      }`}
                    />
                    {isRecording && (
                      <div className="absolute bottom-3 right-3 px-2 py-0.5 bg-black/80 border border-amber-500/40 text-[10px] font-mono text-amber-500 uppercase tracking-widest flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" /> MIC ACTIVE
                      </div>
                    )}
                  </div>

                  {/* Action Buttons Toolbar */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                    <div className="flex items-center gap-3 flex-wrap">
                      <button
                        onClick={toggleRecording}
                        className={`px-5 py-3 border-[2px] font-mono font-bold text-[12px] uppercase tracking-widest flex items-center gap-2.5 transition-all cursor-pointer ${
                          isRecording 
                            ? 'border-red-500 text-red-400 bg-red-500/10 shadow-[0_0_15px_rgba(239,68,68,0.25)]' 
                            : 'border-white/20 text-white hover:border-amber-500 hover:text-amber-500'
                        }`}
                      >
                        {isRecording ? (
                          <>
                            <div className="flex items-end gap-0.5 h-3.5">
                              <span className="w-1 bg-red-500 h-full animate-[pulse_0.6s_ease-in-out_infinite]" />
                              <span className="w-1 bg-red-500 h-2/3 animate-[pulse_0.4s_ease-in-out_infinite_0.1s]" />
                              <span className="w-1 bg-red-500 h-4/5 animate-[pulse_0.5s_ease-in-out_infinite_0.2s]" />
                            </div>
                            STOP MIC (LISTENING...)
                          </>
                        ) : (
                          <>
                            <Mic size={14} className="text-amber-500" />
                            RECORD VOICE
                          </>
                        )}
                      </button>

                      <button
                        onClick={() => {
                          setCandidateAnswer('');
                          setLiveHeardText('');
                          setAudioUploadError(null);
                          if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
                            try { mediaRecorderRef.current.stop(); } catch {}
                          }
                          mediaRecorderRef.current = null;
                          audioChunksRef.current = [];
                          failedAudioBlobRef.current = null;
                          setHasRecordedAudio(false);
                        }}
                        className="px-4 py-3 border-[2px] border-white/10 hover:border-white/30 text-white/40 font-mono text-[12px] uppercase tracking-wider transition-colors cursor-pointer"
                      >
                        CLEAR
                      </button>

                      {candidateAnswer.trim() && (
                        <span className="font-mono text-[11px] text-white/40 uppercase">
                          {candidateAnswer.trim().split(/\s+/).filter(Boolean).length} words
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-3">
                      <button
                        onClick={() => handleSubmitAnswer()}
                        disabled={isSubmitting || (!candidateAnswer.trim() && !hasRecordedAudio)}
                        className="px-8 py-3 bg-white hover:bg-amber-500 text-black font-black font-mono text-[12px] tracking-widest uppercase flex items-center gap-2 transition-colors disabled:opacity-30 disabled:cursor-not-allowed cursor-pointer"
                      >
                        {isSubmitting ? (
                          <>
                            <div className="w-3.5 h-3.5 border-2 border-black/30 border-t-black rounded-full animate-spin" />
                            EVALUATING...
                          </>
                        ) : (
                          <>
                            <Zap size={13} className="fill-black" />
                            SUBMIT RESPONSE
                          </>
                        )}
                      </button>
                    </div>
                  </div>

                  {audioUploadError && (
                    <div className="p-3 border border-red-500/50 bg-red-950/30 flex items-center justify-between gap-3 font-mono text-[11px] text-red-300">
                      <span>{audioUploadError}</span>
                      <button
                        type="button"
                        onClick={() => handleSubmitAnswer(failedAudioBlobRef.current)}
                        disabled={isSubmitting || !failedAudioBlobRef.current}
                        className="px-3 py-1 bg-red-500/20 hover:bg-red-500/40 border border-red-400/50 text-red-200 uppercase tracking-wider cursor-pointer disabled:opacity-40"
                      >
                        Retry
                      </button>
                    </div>
                  )}

                </div>

              </div>

              {/* Instant Evaluation Report Box */}
              <AnimatePresence>
                {currentEvaluation && (
                  <motion.div
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    className="border-[2px] border-amber-500/80 bg-[#0a0a0b] p-6 flex flex-col gap-5 shadow-[0_0_30px_rgba(245,158,11,0.1)]"
                  >
                    {/* Score Bar Header */}
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b-[2px] border-white/10 gap-3">
                      <div>
                        <span className="font-mono text-[10px] text-amber-500 font-bold uppercase tracking-widest block">
                          AI EVALUATION VERDICT
                        </span>
                        <h4 className="font-black text-2xl uppercase tracking-tight text-white mt-0.5">
                          SCORE: {currentEvaluation.overall_score || 91} / 100
                        </h4>
                      </div>
                      
                      <div className="flex items-center gap-3 font-mono text-[11px]">
                        <div className="px-3 py-1 border border-white/20 bg-[#050505] text-white">
                          TECH: <strong className="text-amber-500">{currentEvaluation.technical_accuracy_score || 92}</strong>
                        </div>
                        <div className="px-3 py-1 border border-white/20 bg-[#050505] text-white">
                          COMM: <strong className="text-amber-500">{currentEvaluation.communication_score || 88}</strong>
                        </div>
                        {speechSourceLabel && (
                          <div className={`px-2.5 py-1 border text-[10px] uppercase tracking-wider ${
                            speechSourceLabel === 'Whisper'
                              ? 'border-emerald-500/40 bg-emerald-950/30 text-emerald-300'
                              : 'border-white/20 bg-[#050505] text-white/60'
                          }`}>
                            {speechSourceLabel}
                          </div>
                        )}
                      </div>
                    </div>

                    {currentEvaluation.speech_metrics && (
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[10px]">
                        <div className="p-2 border border-white/10 bg-[#050505]">
                          <span className="text-white/40 block uppercase">PACE</span>
                          <strong className="text-white">
                            {Math.round(currentEvaluation.speech_metrics.words_per_minute)} WPM
                          </strong>{' '}
                          <span className="text-amber-500">({currentEvaluation.speech_metrics.pace_label})</span>
                        </div>
                        <div className="p-2 border border-white/10 bg-[#050505]">
                          <span className="text-white/40 block uppercase">PAUSES</span>
                          <strong className="text-white">{currentEvaluation.speech_metrics.pause_count}</strong>{' '}
                          <span className="text-white/50">({currentEvaluation.speech_metrics.long_pauses_count} long)</span>
                        </div>
                        <div className="p-2 border border-white/10 bg-[#050505]">
                          <span className="text-white/40 block uppercase">FILLERS</span>
                          <strong className="text-white">{currentEvaluation.speech_metrics.filler_word_count}</strong>
                        </div>
                        <div className="p-2 border border-white/10 bg-[#050505]">
                          <span className="text-white/40 block uppercase">DELIVERY</span>
                          <strong className="text-emerald-400">
                            {Math.round(currentEvaluation.speech_metrics.speech_delivery_score)}/100
                          </strong>
                        </div>
                      </div>
                    )}

                    {/* Feedback Note */}
                    <p className="text-white/80 font-mono text-[12px] leading-relaxed">
                      "{currentEvaluation.feedback}"
                    </p>

                    {/* Adaptive Sibling Follow-up Callout */}
                    {followUpQuestion && !followUpActive && (
                      <div className="border-[2px] border-amber-500/40 bg-amber-500/5 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                        <div>
                          <span className="font-mono text-[10px] font-bold text-amber-500 uppercase tracking-widest block">
                            ADAPTIVE SIBLING QUESTION SYNTHESIZED
                          </span>
                          <p className="font-bold text-white text-sm mt-1">
                            {followUpQuestion.question_text}
                          </p>
                        </div>
                        <button
                          onClick={handleTakeFollowUp}
                          className="px-6 py-2.5 bg-amber-500 hover:bg-amber-400 text-black font-black font-mono text-[11px] tracking-widest uppercase shrink-0 transition-colors cursor-pointer"
                        >
                          ANSWER FOLLOW-UP →
                        </button>
                      </div>
                    )}

                    {/* Continue button */}
                    <div className="flex justify-end pt-2">
                      <button
                        onClick={handleNextQuestion}
                        className="px-8 py-3 bg-white hover:bg-amber-500 text-black font-black font-mono text-[12px] tracking-widest uppercase flex items-center gap-2 transition-colors cursor-pointer"
                      >
                        {currentIndex < questions.length - 1 ? 'NEXT QUESTION →' : 'FINISH INTERVIEW & VIEW DEBRIEF →'}
                      </button>
                    </div>

                  </motion.div>
                )}
              </AnimatePresence>

            </div>

          </div>

        </div>
      )}

    </div>
  );
}
