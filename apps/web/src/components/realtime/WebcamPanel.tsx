"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ConnectionStatus } from "./EmotionBadge";
import type { ConnectionState } from "@/types";

interface WebcamPanelProps {
  connectionState: ConnectionState;
  onSendFrame: (frameB64: string) => void;
}

export function WebcamPanel({ connectionState, onSendFrame }: WebcamPanelProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isStreaming, setIsStreaming] = useState(false);

  const startCamera = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, facingMode: "user" },
      });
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
    if (!isStreaming) return;

    const interval = setInterval(() => {
      const video = videoRef.current;
      if (!video || video.readyState < 2) return;

      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext("2d")!.drawImage(video, 0, 0);
      const dataUrl = canvas.toDataURL("image/jpeg", 0.7);
      onSendFrame(dataUrl);
    }, 100);

    return () => clearInterval(interval);
  }, [isStreaming, onSendFrame]);

  return (
    <Card className="p-4 bg-slate-900/80 border-slate-700">
      <div className="space-y-4">
        <div className="relative rounded-lg overflow-hidden bg-slate-950 aspect-video">
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            className="w-full h-full object-cover"
          />
          {!isStreaming && (
            <div className="absolute inset-0 flex items-center justify-center bg-slate-900">
              <span className="text-slate-500">Camera inactive</span>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between">
          <div className="flex gap-2">
            {!isStreaming ? (
              <Button onClick={startCamera} className="bg-blue-600 hover:bg-blue-700">
                Start Camera
              </Button>
            ) : (
              <Button onClick={stopCamera} variant="destructive">
                Stop Camera
              </Button>
            )}
          </div>
          <ConnectionStatus state={connectionState} />
        </div>

        <div className="text-xs text-slate-500 text-center">
          {isStreaming
            ? "Streaming frames to backend..."
            : "Click Start Camera to begin sign detection"}
        </div>
      </div>
    </Card>
  );
}
