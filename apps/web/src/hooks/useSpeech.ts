import { useState, useEffect, useRef, useCallback } from "react";

export interface SpeechVoice {
  name: string;
  lang: string;
  voiceURI: string;
}

interface UseSpeechOptions {
  voiceName?: string;
  rate?: number;
  pitch?: number;
  cooldownMs?: number;
}

const SPEECH_COOLDOWN_MS = 500;
const VOICE_STORAGE_KEY = "signbridge-speech-voice";

export function useSpeech({
  voiceName: initialVoiceName,
  rate = 1.0,
  pitch = 1.0,
  cooldownMs = SPEECH_COOLDOWN_MS,
}: UseSpeechOptions = {}) {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [pendingQueue, setPendingQueue] = useState<string[]>([]);
  const [availableVoices, setAvailableVoices] = useState<SpeechVoice[]>([]);
  const [selectedVoiceName, setSelectedVoiceName] = useState<string>(() => {
    if (typeof window === "undefined") return "";
    return localStorage.getItem(VOICE_STORAGE_KEY) || "";
  });
  const [speechEnabled, setSpeechEnabled] = useState(true);
  const [lastSpeakTime, setLastSpeakTime] = useState(0);

  const synthRef = useRef<SpeechSynthesis | null>(null);
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const isProcessingRef = useRef(false);

  const loadVoices = useCallback(() => {
    if (typeof window === "undefined" || !window.speechSynthesis) return;
    
    const voices = window.speechSynthesis.getVoices();
    setAvailableVoices(
      voices.map((v) => ({
        name: v.name,
        lang: v.lang,
        voiceURI: v.voiceURI,
      }))
    );
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined" && window.speechSynthesis) {
      synthRef.current = window.speechSynthesis;
      loadVoices();
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }, [loadVoices]);

  useEffect(() => {
    if (selectedVoiceName) {
      localStorage.setItem(VOICE_STORAGE_KEY, selectedVoiceName);
    }
  }, [selectedVoiceName]);

  const canSpeak = useCallback(() => {
    const now = Date.now();
    return now - lastSpeakTime >= cooldownMs;
  }, [lastSpeakTime, cooldownMs]);

  const processQueue = useCallback(() => {
    if (isProcessingRef.current || pendingQueue.length === 0) return;
    
    isProcessingRef.current = true;
    const nextText = pendingQueue[0];
    setPendingQueue((prev) => prev.slice(1));
    
    speak(nextText, false);
    isProcessingRef.current = false;
  }, [pendingQueue]);

  const speak = useCallback(
    (text: string, interrupt: boolean = true) => {
      if (!synthRef.current || !text || !speechEnabled) return;

      const shouldInterrupt = interrupt && synthRef.current.speaking;
      
      if (shouldInterrupt) {
        synthRef.current.cancel();
      }

      if (synthRef.current.speaking || !canSpeak()) {
        if (!pendingQueue.includes(text)) {
          setPendingQueue((prev) => [...prev, text].slice(0, 3));
        }
        return;
      }

      setLastSpeakTime(Date.now());

      const utterance = new SpeechSynthesisUtterance(text);

      const voiceNameToUse = selectedVoiceName || initialVoiceName;
      if (voiceNameToUse) {
        const voices = synthRef.current.getVoices();
        const voice = voices.find((v) => 
          v.name.includes(voiceNameToUse) || v.voiceURI === voiceNameToUse
        );
        if (voice) utterance.voice = voice;
      }

      utterance.rate = rate;
      utterance.pitch = pitch;

      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => {
        setIsSpeaking(false);
        if (pendingQueue.length > 0) {
          setTimeout(processQueue, 100);
        }
      };
      utterance.onerror = () => setIsSpeaking(false);

      synthRef.current.speak(utterance);
      utteranceRef.current = utterance;
    },
    [selectedVoiceName, initialVoiceName, rate, pitch, speechEnabled, pendingQueue, canSpeak, processQueue, lastSpeakTime]
  );

  const speakWithEmotion = useCallback(
    (text: string, emotionRate: number, emotionPitch: number, urgent: boolean = false) => {
      if (!synthRef.current || !text || !speechEnabled) return;

      if (urgent && synthRef.current.speaking) {
        setTimeout(() => {
          speak(text, true);
        }, 300);
        return;
      }

      if (!canSpeak()) {
        setPendingQueue((prev) => [...prev, text].slice(0, 3));
        return;
      }

      if (synthRef.current.speaking) {
        synthRef.current.cancel();
      }

      setLastSpeakTime(Date.now());

      const utterance = new SpeechSynthesisUtterance(text);

      const voiceNameToUse = selectedVoiceName || initialVoiceName;
      if (voiceNameToUse) {
        const voices = synthRef.current.getVoices();
        const voice = voices.find((v) => 
          v.name.includes(voiceNameToUse) || v.voiceURI === voiceNameToUse
        );
        if (voice) utterance.voice = voice;
      }

      utterance.rate = rate * emotionRate;
      utterance.pitch = pitch * emotionPitch;

      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => {
        setIsSpeaking(false);
        if (pendingQueue.length > 0) {
          setTimeout(processQueue, 100);
        }
      };
      utterance.onerror = () => setIsSpeaking(false);

      synthRef.current.speak(utterance);
      utteranceRef.current = utterance;
    },
    [selectedVoiceName, initialVoiceName, rate, pitch, speechEnabled, canSpeak, pendingQueue, processQueue, lastSpeakTime]
  );

  const cancel = useCallback(() => {
    if (synthRef.current) {
      synthRef.current.cancel();
      setIsSpeaking(false);
      setPendingQueue([]);
    }
  }, []);

  const pause = useCallback(() => {
    if (synthRef.current) {
      synthRef.current.pause();
    }
  }, []);

  const resume = useCallback(() => {
    if (synthRef.current) {
      synthRef.current.resume();
    }
  }, []);

  const toggleSpeech = useCallback(() => {
    if (speechEnabled) {
      synthRef.current?.cancel();
      setIsSpeaking(false);
      setPendingQueue([]);
    }
    setSpeechEnabled((prev) => !prev);
  }, [speechEnabled]);

  const setVoice = useCallback((name: string) => {
    setSelectedVoiceName(name);
  }, []);

  return {
    isSpeaking,
    pending: pendingQueue,
    speak,
    speakWithEmotion,
    cancel,
    pause,
    resume,
    availableVoices,
    selectedVoiceName,
    setVoice,
    speechEnabled,
    toggleSpeech,
  };
}