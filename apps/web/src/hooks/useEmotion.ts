import { useState, useEffect, useRef, useCallback } from "react";

interface EmotionState {
  emotion: string | null;
  intent: string | null;
  confidence: number;
}

interface UseEmotionOptions {
  onPreview?: (data: EmotionState) => void;
}

export function useEmotion({ onPreview }: UseEmotionOptions = {}) {
  const [emotion, setEmotion] = useState<string | null>(null);
  const [intent, setIntent] = useState<string | null>(null);
  const [preview, setPreview] = useState<EmotionState | null>(null);

  const handlePreview = useCallback(
    (data: {
      gesture?: string;
      emotion?: string | null;
      intent?: string | null;
      confidence?: number;
    }) => {
      if (data.emotion) {
        setEmotion(data.emotion);
      }
      if (data.intent) {
        setIntent(data.intent);
      }

      const previewState: EmotionState = {
        emotion: data.emotion || null,
        intent: data.intent || null,
        confidence: data.confidence || 0,
      };

      setPreview(previewState);
      onPreview?.(previewState);
    },
    [onPreview]
  );

  const getEmoji = useCallback((emo: string | null, intent: string | null): string => {
    if (!emo) return "";

    const emojiMap: Record<string, string> = {
      happy: "😊",
      sad: "😔",
      angry: "😠",
      neutral: "",
    };

    const baseEmoji = emo ? emojiMap[emo] : "";

    if (intent === "urgent") {
      return baseEmoji ? baseEmoji + "⚠️" : "⚠️";
    }
    if (intent === "polite") {
      return baseEmoji ? baseEmoji + "✨" : "✨";
    }

    return baseEmoji;
  }, []);

  return {
    emotion,
    intent,
    preview,
    handlePreview,
    getEmoji,
  };
}