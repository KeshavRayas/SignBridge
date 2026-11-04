"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type {
  ConnectionState,
  WebSocketPayload,
  FinalizedSentence,
  CommitMessage,
  FinalizeMessage,
} from "@/types";
import { useSpeech } from "./useSpeech";
import { useSpeechEnhancement } from "./useSpeechEnhancement";

const MAX_HISTORY = 20;

const RECONNECT_DELAYS = [1000, 2000, 5000, 10000];

function createClientId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `client-${Math.random().toString(36).slice(2)}`;
}

interface UseRealtimeBridgeOptions {
  clientId?: string;
}

export function useRealtimeBridge(options: UseRealtimeBridgeOptions = {}) {
  // Generate a per-tab id so two open tabs do not share server-side state.
  const [clientId] = useState(() => options.clientId ?? createClientId());

  const [connectionState, setConnectionState] = useState<ConnectionState>("connecting");
  const [currentSign, setCurrentSign] = useState<string>("");
  const [currentEmotion, setCurrentEmotion] = useState<string>("neutral");
  const [currentIntent, setCurrentIntent] = useState<string>("neutral");
  const [confidence, setConfidence] = useState<number>(0);
  const [activeSentence, setActiveSentence] = useState<string>("");
  const [finalizedSentences, setFinalizedSentences] = useState<FinalizedSentence[]>([]);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptRef = useRef(0);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const lastEmotionRef = useRef<string>("neutral");
  const lastIntentRef = useRef<string>("neutral");

  const {
    speakWithEmotion,
    speechEnabled,
    toggleSpeech,
    availableVoices,
    selectedVoiceName,
    setVoice,
    isSpeaking,
    cancel,
  } = useSpeech();

  const { getVoiceConfig, isUrgent } = useSpeechEnhancement();

  const getWsUrl = useCallback(() => {
    const baseUrl = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws/live";
    return `${baseUrl}?client_id=${clientId}`;
  }, [clientId]);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    setConnectionState("connecting");

    const wsUrl = getWsUrl();
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnectionState("connected");
      reconnectAttemptRef.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const payload: WebSocketPayload = JSON.parse(event.data);
        handleMessage(payload);
      } catch (e) {
        console.error("Failed to parse WebSocket message:", e);
      }
    };

    ws.onclose = () => {
      setConnectionState("disconnected");
      wsRef.current = null;

      if (reconnectAttemptRef.current < RECONNECT_DELAYS.length) {
        const delay = RECONNECT_DELAYS[reconnectAttemptRef.current];
        reconnectTimeoutRef.current = setTimeout(() => {
          reconnectAttemptRef.current += 1;
          connect();
        }, delay);
      } else {
        setConnectionState("error");
      }
    };

    ws.onerror = () => {
      setConnectionState("error");
    };
  }, [getWsUrl]);

  const handleFinalize = useCallback(
    (finalize: FinalizeMessage) => {
      const emotion = finalize.emotion || lastEmotionRef.current;
      const intent = finalize.intent || lastIntentRef.current;

      const sentence: FinalizedSentence = {
        sentence: finalize.sentence,
        timestamp: finalize.timestamp,
        emotion,
        intent,
      };

      setFinalizedSentences((prev) => {
        const updated = [sentence, ...prev];
        if (updated.length > MAX_HISTORY) {
          return updated.slice(0, MAX_HISTORY);
        }
        return updated;
      });

      const voiceConfig = getVoiceConfig(emotion);
      const urgent = isUrgent(intent);

      speakWithEmotion(finalize.sentence, voiceConfig.rate, voiceConfig.pitch, urgent);

      setActiveSentence("");
      setCurrentSign("");
      setConfidence(0);
    },
    [getVoiceConfig, isUrgent, speakWithEmotion]
  );

  const handleMessage = useCallback(
    (payload: WebSocketPayload) => {
      if (payload.type === "commit") {
        const commit = payload as CommitMessage;
        setCurrentSign(commit.sign);
        setConfidence(commit.confidence);

        if (commit.emotion) {
          setCurrentEmotion(commit.emotion);
          lastEmotionRef.current = commit.emotion;
        }

        if (commit.intent) {
          setCurrentIntent(commit.intent);
          lastIntentRef.current = commit.intent;
        }

        if (commit.sentence) {
          setActiveSentence(commit.sentence);
        }
      } else if (payload.type === "finalize") {
        const finalize = payload as FinalizeMessage;
        handleFinalize(finalize);
      }
    },
    [handleFinalize]
  );

  const sendFrame = useCallback((frameB64: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ frame: frameB64 }));
    }
  }, []);

  const clearHistory = useCallback(() => {
    setFinalizedSentences([]);
  }, []);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    wsRef.current?.close();
    wsRef.current = null;
    setConnectionState("disconnected");
  }, []);

  const replaySentence = useCallback(
    (sentence: FinalizedSentence) => {
      const voiceConfig = getVoiceConfig(sentence.emotion);
      const urgent = isUrgent(sentence.intent);
      speakWithEmotion(sentence.sentence, voiceConfig.rate, voiceConfig.pitch, urgent);
    },
    [getVoiceConfig, isUrgent, speakWithEmotion]
  );

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    connectionState,
    currentSign,
    currentEmotion,
    currentIntent,
    confidence,
    activeSentence,
    finalizedSentences,
    sendFrame,
    clearHistory,
    speechEnabled,
    toggleSpeech,
    availableVoices,
    selectedVoiceName,
    setVoice,
    isSpeaking,
    cancel,
    replaySentence,
  };
}