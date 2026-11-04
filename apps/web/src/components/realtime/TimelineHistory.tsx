"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Volume2 } from "lucide-react";
import type { FinalizedSentence } from "@/types";

interface TimelineHistoryProps {
  sentences: FinalizedSentence[];
  onClear?: () => void;
  onReplay?: (sentence: FinalizedSentence) => void;
}

const emotionDots: Record<string, string> = {
  happy: "bg-mint",
  sad: "bg-sky",
  angry: "bg-coral",
  neutral: "bg-muted",
};

const emotionLabels: Record<string, string> = {
  happy: "Happy",
  sad: "Sad",
  angry: "Angry",
  neutral: "Neutral",
};

function formatTime(timestamp: number): string {
  return new Date(timestamp * 1000).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
}

export function TimelineHistory({
  sentences,
  onClear,
  onReplay,
}: TimelineHistoryProps) {
  const reduceMotion = useReducedMotion();

  return (
    <section className="mt-9" aria-labelledby="history-heading">
      <div className="flex items-baseline justify-between gap-3">
        <h2
          id="history-heading"
          className="font-display text-lg font-medium tracking-[-0.01em] text-paper"
        >
          Earlier
        </h2>
        {sentences.length > 0 && (
          <div className="flex items-baseline gap-3">
            <span className="text-xs tabular-nums text-muted">
              {sentences.length}{" "}
              {sentences.length === 1 ? "sentence" : "sentences"}
            </span>
            {onClear && (
              <button
                type="button"
                onClick={onClear}
                className="text-xs text-muted underline-offset-4 transition-colors hover:text-paper hover:underline"
              >
                Clear
              </button>
            )}
          </div>
        )}
      </div>

      {sentences.length === 0 ? (
        <p className="mt-4 border-t border-white/10 pt-4 text-sm text-muted">
          Finished sentences collect here.
        </p>
      ) : (
        <ol className="mt-2">
          <AnimatePresence initial={false} mode="popLayout">
            {sentences.map((item, index) => (
              <motion.li
                key={`${item.timestamp}-${index}`}
                initial={reduceMotion ? false : { opacity: 0, y: -4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={reduceMotion ? undefined : { opacity: 0 }}
                transition={{ duration: 0.18, ease: "easeOut" }}
                className="group grid grid-cols-[44px_minmax(0,1fr)_auto] items-start gap-3 border-t border-white/10 py-3.5"
              >
                <time
                  dateTime={new Date(item.timestamp * 1000).toISOString()}
                  className="pt-0.5 text-xs tabular-nums text-muted"
                >
                  {formatTime(item.timestamp)}
                </time>

                <div className="min-w-0">
                  <p className="text-[15px] leading-snug text-paper">
                    {item.sentence}
                  </p>
                  <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted">
                    {item.emotion && (
                      <span className="inline-flex items-center gap-1.5">
                        <span
                          className={`h-1 w-1 rounded-full ${
                            emotionDots[item.emotion] ?? emotionDots.neutral
                          }`}
                        />
                        {emotionLabels[item.emotion] ?? item.emotion}
                      </span>
                    )}
                    {item.intent === "urgent" && (
                      <span className="font-medium text-coral">Urgent</span>
                    )}
                  </div>
                </div>

                {onReplay && (
                  <button
                    type="button"
                    onClick={() => onReplay(item)}
                    aria-label={`Replay ${item.sentence}`}
                    className="mt-0.5 rounded-lg p-2 text-muted transition-colors hover:bg-white/5 hover:text-paper focus-visible:opacity-100 sm:opacity-0 sm:group-hover:opacity-100"
                  >
                    <Volume2 className="h-4 w-4" />
                  </button>
                )}
              </motion.li>
            ))}
          </AnimatePresence>
        </ol>
      )}
    </section>
  );
}
