"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { useMediaPipe } from "@/hooks/useMediaPipe";
import { useWebSocket } from "@/hooks/useWebSocket";

interface TranslationResult {
  sign: string;
  confidence: number;
  sentence: string;
}

export default function CameraFeed() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [result, setResult] = useState<TranslationResult | null>(null);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const sendCounter = useRef(0);

  const { landmarks, isLoading: mpLoading, detectLandmarks } = useMediaPipe({ smoothingFrames: 30 });
  const { isConnected, sendMessage } = useWebSocket({
    url: "ws://localhost:8000/ws/live",
    onMessage: (data) => {
      setResult(data);
      if (data.sentence && "speechSynthesis" in window) {
        setIsSpeaking(true);
        const utterance = new SpeechSynthesisUtterance(data.sentence);
        utterance.onend = () => setIsSpeaking(false);
        window.speechSynthesis.speak(utterance);
      }
    },
  });

  const startCamera = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        setIsStreaming(true);
      }
    } catch (err) {
      console.error("Camera error:", err);
    }
  }, []);

  const stopCamera = useCallback(() => {
    if (videoRef.current?.srcObject) {
      const tracks = (videoRef.current.srcObject as MediaStream).getTracks();
      tracks.forEach((track) => track.stop());
      videoRef.current.srcObject = null;
      setIsStreaming(false);
    }
  }, []);

  useEffect(() => {
    if (!isStreaming || !videoRef.current) return;

    const interval = setInterval(() => {
      const buffered = detectLandmarks(videoRef.current!);
      if (buffered && buffered.length === 30) {
        sendCounter.current += 1;
        if (sendCounter.current >= 15) {
          sendMessage({ landmarks: buffered });
          sendCounter.current = 0;
        }
      }
    }, 100);

    return () => clearInterval(interval);
  }, [isStreaming, detectLandmarks, sendMessage]);

  return (
    <div className="space-y-4">
      <div className="relative rounded-lg overflow-hidden bg-slate-900 aspect-video">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="w-full h-full object-cover"
        />
        {mpLoading && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-900/80">
            <p className="text-white">Loading MediaPipe...</p>
          </div>
        )}
      </div>

      <div className="flex gap-2">
        {!isStreaming ? (
          <button
            onClick={startCamera}
            className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
          >
            Start Camera
          </button>
        ) : (
          <button
            onClick={stopCamera}
            className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
          >
            Stop Camera
          </button>
        )}
        <div className="flex items-center gap-2 text-sm">
          <span className={`w-2 h-2 rounded-full ${isConnected ? "bg-green-500" : "bg-red-500"}`} />
          <span className="text-slate-300">{isConnected ? "Connected" : "Disconnected"}</span>
        </div>
      </div>

      {result && (
        <div className="space-y-2 p-4 bg-slate-800 rounded-lg">
          <div className="flex justify-between">
            <span className="text-slate-300">Sign:</span>
            <span className="text-white font-semibold">{result.sign}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-300">Confidence:</span>
            <span className="text-white">{(result.confidence * 100).toFixed(1)}%</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-300">Sentence:</span>
            <span className="text-white">{result.sentence}</span>
          </div>
          {isSpeaking && (
            <div className="flex items-center gap-2 text-blue-400">
              <span className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />
              <span className="text-sm">Speaking...</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
