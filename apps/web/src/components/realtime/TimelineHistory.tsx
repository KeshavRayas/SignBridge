"use client";

import { motion, AnimatePresence } from "framer-motion";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Play, Volume2 } from "lucide-react";
import type { FinalizedSentence } from "@/types";

interface TimelineHistoryProps {
  sentences: FinalizedSentence[];
  onClear?: () => void;
  onReplay?: (sentence: FinalizedSentence) => void;
}

function formatRelativeTime(timestamp: number): string {
  const now = Date.now();
  const diff = now - timestamp * 1000;

  if (diff < 5000) return "just now";
  if (diff < 60000) return `${Math.floor(diff / 1000)}s ago`;
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
  return new Date(timestamp * 1000).toLocaleTimeString();
}

const emotionColors: Record<string, string> = {
  happy: "bg-green-500/20 text-green-400",
  sad: "bg-blue-500/20 text-blue-400",
  angry: "bg-red-500/20 text-red-400",
  neutral: "bg-slate-500/20 text-slate-400",
};

export function TimelineHistory({ sentences, onClear, onReplay }: TimelineHistoryProps) {
  return (
    <Card className="p-6 bg-slate-900/80 border-slate-700">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-medium text-slate-300">History</h2>
        {sentences.length > 0 && onClear && (
          <button
            onClick={onClear}
            className="text-xs text-slate-500 hover:text-slate-300 transition-colors"
          >
            Clear
          </button>
        )}
      </div>

      <div className="space-y-3 max-h-[400px] overflow-y-auto pr-2">
        <AnimatePresence mode="popLayout">
          {sentences.length === 0 ? (
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-slate-500 italic text-center py-8"
            >
              No finalized sentences yet
            </motion.p>
          ) : (
            sentences.map((item, index) => (
              <motion.div
                key={`${item.timestamp}-${index}`}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                transition={{ duration: 0.3, delay: index * 0.05 }}
                className="p-4 rounded-lg bg-slate-800/50 border border-slate-700/50 hover:border-slate-600/50 transition-colors group"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1">
                    <p className="text-white text-lg leading-snug">{item.sentence}</p>
                  </div>
                  
                  <div className="flex items-center gap-2 shrink-0">
                    {onReplay && (
                      <button
                        onClick={() => onReplay(item)}
                        className="p-2 rounded-lg bg-slate-700/50 hover:bg-blue-500/20 hover:text-blue-400 text-slate-400 opacity-0 group-hover:opacity-100 transition-all"
                        aria-label={`Replay: ${item.sentence}`}
                      >
                        <Volume2 className="w-4 h-4" />
                      </button>
                    )}
                    
                    <div className="flex flex-col items-end gap-1">
                      <span className="text-xs text-slate-500">
                        {formatRelativeTime(item.timestamp)}
                      </span>
                      {item.emotion && item.emotion !== "neutral" && (
                        <Badge className={`${emotionColors[item.emotion] || emotionColors.neutral} border-0 text-xs`}>
                          {item.emotion}
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              </motion.div>
            ))
          )}
        </AnimatePresence>
      </div>

      {sentences.length > 0 && (
        <div className="mt-4 pt-4 border-t border-slate-700/50 text-center">
          <span className="text-xs text-slate-500">
            {sentences.length} sentence{sentences.length !== 1 ? "s" : ""} finalized
          </span>
        </div>
      )}
    </Card>
  );
}