"use client";

import type { ConnectionState } from "@/types";

const connectionStyles: Record<
  ConnectionState,
  { label: string; dot: string; text: string }
> = {
  connecting: {
    label: "Connecting",
    dot: "bg-[#e6b45c]",
    text: "text-[#e6b45c]",
  },
  connected: { label: "Live", dot: "bg-mint", text: "text-mint" },
  disconnected: { label: "Offline", dot: "bg-muted", text: "text-muted" },
  error: { label: "Unavailable", dot: "bg-coral", text: "text-coral" },
};

export function ConnectionStatus({ state }: { state: ConnectionState }) {
  const style = connectionStyles[state];

  return (
    <div
      className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5"
      role="status"
      aria-live="polite"
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      <span className={`text-xs font-medium ${style.text}`}>{style.label}</span>
    </div>
  );
}

const moodStyles: Record<string, { label: string; dot: string; text: string }> = {
  happy: { label: "Happy", dot: "bg-[#2f8b68]", text: "text-[#1f6b4d]" },
  sad: { label: "Sad", dot: "bg-[#5b7fd4]", text: "text-[#2e4f9e]" },
  angry: { label: "Angry", dot: "bg-[#e15432]", text: "text-[#b23a1e]" },
  neutral: {
    label: "Neutral",
    dot: "bg-paperink/40",
    text: "text-paperink/60",
  },
};

const intentStyles: Record<string, { label: string; text: string }> = {
  polite: { label: "Polite", text: "text-[#1f6b4d]" },
  urgent: { label: "Urgent", text: "text-[#b23a1e]" },
  neutral: { label: "Steady", text: "text-paperink/60" },
};

export function AffectReadout({
  emotion,
  intent,
}: {
  emotion: string;
  intent: string;
}) {
  const mood = moodStyles[emotion] ?? moodStyles.neutral;
  const tone = intentStyles[intent] ?? intentStyles.neutral;

  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
      <div className="flex items-center gap-2">
        <span className="text-xs text-paperink/60">Mood</span>
        <span className={`h-1.5 w-1.5 rounded-full ${mood.dot}`} />
        <span className={`text-sm ${mood.text}`}>{mood.label}</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-xs text-paperink/60">Tone</span>
        <span className={`text-sm ${tone.text}`}>{tone.label}</span>
      </div>
    </div>
  );
}
