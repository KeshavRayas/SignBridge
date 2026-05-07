import { useCallback } from "react";

interface VoiceConfig {
  rate: number;
  pitch: number;
  label: string;
}

const EMOTION_VOICE_MAP: Record<string, VoiceConfig> = {
  happy: { rate: 1.1, pitch: 1.1, label: "Happy" },
  sad: { rate: 0.9, pitch: 0.9, label: "Sad" },
  urgent: { rate: 1.2, pitch: 1.0, label: "Urgent" },
  angry: { rate: 1.15, pitch: 0.85, label: "Angry" },
  neutral: { rate: 1.0, pitch: 1.0, label: "Neutral" },
};

export function useSpeechEnhancement() {
  const getVoiceConfig = useCallback(
    (emotion: string | null | undefined): VoiceConfig => {
      if (!emotion) return EMOTION_VOICE_MAP.neutral;
      return EMOTION_VOICE_MAP[emotion] || EMOTION_VOICE_MAP.neutral;
    },
    []
  );

  const isUrgent = useCallback((intent: string | null | undefined): boolean => {
    return intent === "urgent";
  }, []);

  return {
    getVoiceConfig,
    isUrgent,
    EMOTION_VOICE_MAP,
  };
}