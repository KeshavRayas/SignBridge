"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Volume2, VolumeX } from "lucide-react";
import { AffectReadout } from "./Status";
import { VoiceSelector } from "./VoiceSelector";
import type { SpeechVoice } from "@/hooks/useSpeech";

interface LiveTranscriptProps {
  sentence: string;
  sign: string;
  confidence: number;
  emotion: string;
  intent: string;
  speechEnabled: boolean;
  onToggleSpeech: () => void;
  availableVoices: SpeechVoice[];
  selectedVoiceName: string;
  onSelectVoice: (name: string) => void;
  isSpeaking: boolean;
  onCancelSpeech: () => void;
}

const MAX_TICKS = 10;

export function LiveTranscript({
  sentence,
  sign,
  confidence,
  emotion,
  intent,
  speechEnabled,
  onToggleSpeech,
  availableVoices,
  selectedVoiceName,
  onSelectVoice,
  isSpeaking,
  onCancelSpeech,
}: LiveTranscriptProps) {
  const reduceMotion = useReducedMotion();

  const isDetecting = !sign || sign === "DETECTING";
  const isError = sign === "ERROR";
  const displaySign = isDetecting || isError ? null : sign;
  const percent = Math.round(confidence * 100);
  const filledTicks = Math.round(confidence * MAX_TICKS);

  return (
    <section
      className="relative rounded-[10px] bg-paper px-5 py-6 text-paperink shadow-[0_1px_0_rgba(255,255,255,0.55)_inset,0_28px_60px_-30px_rgba(0,0,0,0.75)] sm:px-7 sm:py-7"
      aria-labelledby="transcript-heading"
    >
      <div className="flex items-start justify-between gap-6">
        <div>
          <h2
            id="transcript-heading"
            className="text-sm font-medium text-paperink/60"
          >
            Live transcript
          </h2>
          <p className="mt-1 text-xs text-paperink/60">
            {isError
              ? "Interpreter error"
              : displaySign
                ? "Reading your sign"
                : "Waiting for a sign"}
          </p>
        </div>

        <div className="shrink-0 text-right">
          <div
            className="flex items-center justify-end gap-2"
            aria-label={`Confidence ${displaySign ? percent : 0} percent`}
          >
            <div className="flex gap-[3px]" aria-hidden="true">
              {Array.from({ length: MAX_TICKS }).map((_, index) => (
                <span
                  key={index}
                  className={`h-3 w-[3px] rounded-full ${
                    index < filledTicks ? "bg-coral" : "bg-paperink/20"
                  }`}
                />
              ))}
            </div>
            <span className="w-8 text-right text-xs font-medium tabular-nums text-paperink/60">
              {displaySign ? `${percent}%` : "—"}
            </span>
          </div>
          <p className="mt-1 text-[11px] text-paperink/55">match</p>
        </div>
      </div>

      <div
        className="mt-8 min-h-[120px] sm:min-h-[164px]"
        aria-live="polite"
        aria-atomic="true"
      >
        <AnimatePresence mode="wait" initial={false}>
          {sentence ? (
            <motion.p
              key={sentence}
              initial={reduceMotion ? false : { opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={reduceMotion ? undefined : { opacity: 0, y: -4 }}
              transition={{ duration: 0.18, ease: "easeOut" }}
              className="max-w-[26ch] font-display text-[clamp(1.9rem,3.1vw,2.85rem)] leading-[1.08] font-semibold tracking-[-0.025em] text-paperink"
            >
              {sentence}
              <span
                className="caret-blink ml-1 inline-block h-[0.78em] w-[3px] translate-y-[0.06em] bg-coral align-baseline"
                aria-hidden="true"
              />
            </motion.p>
          ) : (
            <motion.div
              key={isError ? "error" : "empty"}
              initial={false}
              className="max-w-[30ch]"
            >
              <p className="font-display text-[clamp(1.55rem,2.4vw,2.05rem)] leading-[1.15] tracking-[-0.02em] text-paperink/55">
                {isError ? "Something went wrong." : "Sign a word to start."}
              </p>
              <p className="mt-3 text-sm leading-relaxed text-paperink/65">
                {isError
                  ? "Restart the camera to reconnect to the interpreter."
                  : "Your sentence appears here, one sign at a time."}
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <div className="mt-7 flex flex-wrap items-center gap-x-7 gap-y-3 border-t border-paperink/10 pt-4">
        <div className="flex items-baseline gap-2">
          <span className="text-xs text-paperink/60">Last sign</span>
          <span
            className={
              displaySign
                ? "font-display text-sm font-semibold tracking-wide text-paperink"
                : "text-sm text-paperink/40"
            }
          >
            {displaySign ?? "None"}
          </span>
        </div>
        <AffectReadout emotion={emotion} intent={intent} />
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-paperink/10 pt-4">
        <div className="flex items-center gap-3">
          <button
            type="button"
            role="switch"
            aria-checked={speechEnabled}
            onClick={onToggleSpeech}
            className="group inline-flex items-center gap-2.5 text-sm text-paperink/75"
          >
            <span
              className={`relative flex h-5 w-9 items-center rounded-full transition-colors ${
                speechEnabled ? "bg-coral" : "bg-paperink/20"
              }`}
            >
              <span
                className={`h-3.5 w-3.5 rounded-full bg-paper shadow-sm transition-transform ${
                  speechEnabled ? "translate-x-[18px]" : "translate-x-[3px]"
                }`}
              />
            </span>
            <span className="inline-flex items-center gap-1.5">
              {speechEnabled ? (
                <Volume2 className="h-3.5 w-3.5" />
              ) : (
                <VolumeX className="h-3.5 w-3.5" />
              )}
              {speechEnabled ? "Speaking aloud" : "Speech off"}
            </span>
          </button>

          {isSpeaking && speechEnabled && (
            <button
              type="button"
              onClick={onCancelSpeech}
              className="text-xs font-medium text-[#b23a1e] underline-offset-4 hover:underline"
            >
              Stop
            </button>
          )}
        </div>

        {speechEnabled && (
          <VoiceSelector
            voices={availableVoices}
            selectedVoice={selectedVoiceName}
            onSelectVoice={onSelectVoice}
          />
        )}
      </div>
    </section>
  );
}
