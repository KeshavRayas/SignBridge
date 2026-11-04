"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Camera, Hand, Square, TriangleAlert } from "lucide-react";
import type { ConnectionState } from "@/types";

interface WebcamPanelProps {
  connectionState: ConnectionState;
  onSendFrame: (frameB64: string) => void;
  sign: string;
  confidence: number;
}

type CameraState = "idle" | "starting" | "live" | "error";

const FRAME_INTERVAL_MS = 100;

export function WebcamPanel({
  connectionState,
  onSendFrame,
  sign,
  confidence,
}: WebcamPanelProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const requestIdRef = useRef(0);
  const [cameraState, setCameraState] = useState<CameraState>("idle");
  const [errorMessage, setErrorMessage] = useState("");
  const reduceMotion = useReducedMotion();

  const stopCamera = useCallback(() => {
    // Invalidate a pending getUserMedia call so a late permission grant
    // cannot turn the camera back on after the user cancelled.
    requestIdRef.current += 1;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setCameraState("idle");
  }, []);

  const startCamera = useCallback(async () => {
    const requestId = requestIdRef.current + 1;
    requestIdRef.current = requestId;
    setCameraState("starting");
    setErrorMessage("");

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 640 },
          height: { ideal: 480 },
          facingMode: "user",
        },
        audio: false,
      });

      if (requestId !== requestIdRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }

      streamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play().catch(() => undefined);
      }

      setCameraState("live");
    } catch (error) {
      if (requestId !== requestIdRef.current) return;

      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;

      if (error instanceof DOMException && error.name === "NotAllowedError") {
        setErrorMessage(
          "Camera access was blocked. Allow it in your browser, then try again."
        );
      } else if (error instanceof DOMException && error.name === "NotFoundError") {
        setErrorMessage("No camera was found. Connect one, then try again.");
      } else {
        setErrorMessage(
          "The camera could not start. Close other apps using it and try again."
        );
      }

      setCameraState("error");
    }
  }, []);

  useEffect(() => {
    return () => {
      requestIdRef.current += 1;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (cameraState !== "live") return;

    const interval = window.setInterval(() => {
      const video = videoRef.current;
      if (!video || video.readyState < 2 || video.videoWidth === 0) return;

      let canvas = canvasRef.current;
      if (!canvas) {
        canvas = document.createElement("canvas");
        canvasRef.current = canvas;
      }

      if (
        canvas.width !== video.videoWidth ||
        canvas.height !== video.videoHeight
      ) {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
      }

      const context = canvas.getContext("2d");
      if (!context) return;

      context.drawImage(video, 0, 0, canvas.width, canvas.height);
      onSendFrame(canvas.toDataURL("image/jpeg", 0.7));
    }, FRAME_INTERVAL_MS);

    return () => window.clearInterval(interval);
  }, [cameraState, onSendFrame]);

  const isLive = cameraState === "live";
  const isStarting = cameraState === "starting";
  const isError = sign === "ERROR";
  const hasSign = Boolean(sign) && sign !== "DETECTING" && !isError;
  const percent = Math.round(confidence * 100);

  return (
    <section aria-labelledby="camera-heading">
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <h2
          id="camera-heading"
          className="font-display text-base font-medium text-paper"
        >
          Camera
        </h2>
        <p className="text-xs text-muted">
          {isLive ? "Live preview" : isStarting ? "Opening" : "Standby"}
        </p>
      </div>

      <div className="rounded-[28px] bg-panel p-2.5 shadow-[0_30px_80px_-40px_rgba(0,0,0,0.9)] ring-1 ring-white/10">
        <div className="relative aspect-[4/3] overflow-hidden rounded-[20px] bg-[#08110f]">
          <video
            ref={videoRef}
            autoPlay
            muted
            playsInline
            aria-label="Live camera preview"
            className="h-full w-full -scale-x-100 object-cover"
          />

          <div
            className="pointer-events-none absolute inset-3"
            aria-hidden="true"
          >
            <span className="absolute top-0 left-0 h-5 w-5 border-t border-l border-white/25" />
            <span className="absolute top-0 right-0 h-5 w-5 border-t border-r border-white/25" />
            <span className="absolute bottom-0 left-0 h-5 w-5 border-b border-l border-white/25" />
            <span className="absolute right-0 bottom-0 h-5 w-5 border-r border-b border-white/25" />
          </div>

          {isLive && (
            <div className="absolute top-4 left-4 flex items-center gap-2 rounded-full bg-ink/70 px-2.5 py-1 backdrop-blur-sm">
              <span className="h-1.5 w-1.5 rounded-full bg-coral" />
              <span className="text-[11px] font-medium text-paper">Live</span>
            </div>
          )}

          <AnimatePresence>
            {hasSign && (
              <motion.div
                key={sign}
                initial={
                  reduceMotion ? false : { opacity: 0, y: 6, rotate: -2 }
                }
                animate={{ opacity: 1, y: 0, rotate: -2 }}
                exit={reduceMotion ? undefined : { opacity: 0 }}
                transition={{ duration: 0.16, ease: "easeOut" }}
                className="absolute top-4 right-4 rounded-lg border-2 border-coral bg-ink/80 px-3 py-1.5 text-right backdrop-blur-sm"
              >
                <span className="block font-display text-lg leading-none font-bold tracking-wide text-coral">
                  {sign}
                </span>
                <span className="mt-1 block text-[10px] tabular-nums text-paper/60">
                  {percent}% match
                </span>
              </motion.div>
            )}
          </AnimatePresence>

          {isError && (
            <div className="absolute top-4 right-4 rounded-lg border border-coral/60 bg-ink/80 px-3 py-1.5 text-xs text-coral backdrop-blur-sm">
              Interpreter error
            </div>
          )}

          {!isLive && (
            <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 px-6 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-full border border-white/10 bg-white/[0.03]">
                {isStarting ? (
                  <span className="h-5 w-5 animate-spin rounded-full border-2 border-white/20 border-t-coral" />
                ) : cameraState === "error" ? (
                  <TriangleAlert className="h-5 w-5 text-coral" />
                ) : (
                  <Hand className="h-5 w-5 text-muted" />
                )}
              </div>
              <div>
                <p className="font-display text-xl font-medium tracking-[-0.01em] text-paper">
                  {isStarting
                    ? "Opening camera"
                    : cameraState === "error"
                      ? "Camera unavailable"
                      : "Camera is off"}
                </p>
                <p className="mx-auto mt-1 max-w-[36ch] text-sm leading-relaxed text-muted">
                  {isStarting
                    ? "Give it a moment."
                    : cameraState === "error"
                      ? errorMessage
                      : "Turn it on to start signing."}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={isLive ? stopCamera : startCamera}
          disabled={isStarting}
          className={
            isLive
              ? "inline-flex h-11 items-center gap-2 rounded-xl border border-white/15 bg-white/[0.04] px-5 text-sm font-semibold text-paper transition-colors hover:bg-white/[0.08] disabled:cursor-not-allowed disabled:opacity-60"
              : "inline-flex h-11 items-center gap-2 rounded-xl bg-coral px-5 text-sm font-semibold text-ink transition-colors hover:bg-[#ff7f5f] disabled:cursor-not-allowed disabled:opacity-60"
          }
        >
          {isLive ? (
            <Square className="h-3.5 w-3.5 fill-current" />
          ) : (
            <Camera className="h-4 w-4" />
          )}
          {isStarting
            ? "Opening camera…"
            : isLive
              ? "Stop camera"
              : cameraState === "error"
                ? "Try again"
                : "Turn on camera"}
        </button>

        {isStarting ? (
          <button
            type="button"
            onClick={stopCamera}
            className="text-xs text-muted underline-offset-4 transition-colors hover:text-paper hover:underline"
          >
            Cancel
          </button>
        ) : (
          <p className="text-sm text-muted">
            {isLive ? "Hold a sign, then let go." : "Best in a well-lit room."}
          </p>
        )}
      </div>

      {isLive && connectionState !== "connected" && (
        <p className="mt-2 text-xs text-coral">
          {connectionState === "connecting"
            ? "Connecting to the interpreter…"
            : "The interpreter is offline. Frames are not being processed."}
        </p>
      )}
    </section>
  );
}
