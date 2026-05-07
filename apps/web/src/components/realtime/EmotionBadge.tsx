"use client";

import { motion, AnimatePresence } from "framer-motion";
import { Badge } from "@/components/ui/badge";
import type { ConnectionState } from "@/types";

interface EmotionBadgeProps {
  emotion: string;
  intent: string;
}

const emotionConfig: Record<string, { emoji: string; label: string; color: string }> = {
  happy: { emoji: "😊", label: "Happy", color: "bg-green-500/20 text-green-400 border-green-500/30" },
  sad: { emoji: "😔", label: "Sad", color: "bg-blue-500/20 text-blue-400 border-blue-500/30" },
  angry: { emoji: "😠", label: "Angry", color: "bg-red-500/20 text-red-400 border-red-500/30" },
  neutral: { emoji: "😐", label: "Neutral", color: "bg-slate-500/20 text-slate-400 border-slate-500/30" },
};

const intentConfig: Record<string, { emoji: string; label: string }> = {
  urgent: { emoji: "⚠️", label: "Urgent" },
  polite: { emoji: "✨", label: "Polite" },
  neutral: { emoji: "", label: "" },
};

export function EmotionBadge({ emotion, intent }: EmotionBadgeProps) {
  const emotionData = emotionConfig[emotion] || emotionConfig.neutral;
  const intentData = intentConfig[intent] || intentConfig.neutral;

  return (
    <div className="flex items-center gap-2">
      <AnimatePresence mode="wait">
        <motion.div
          key={emotion}
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.8 }}
          transition={{ duration: 0.2 }}
        >
          <Badge className={`${emotionData.color} border px-3 py-1`}>
            <span className="mr-1">{emotionData.emoji}</span>
            {emotionData.label}
          </Badge>
        </motion.div>
      </AnimatePresence>

      {intentData.emoji && (
        <AnimatePresence>
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 10 }}
            transition={{ duration: 0.15 }}
          >
            <Badge variant="outline" className="border-slate-600 text-slate-400">
              {intentData.emoji} {intentData.label}
            </Badge>
          </motion.div>
        </AnimatePresence>
      )}
    </div>
  );
}

interface ConnectionStatusProps {
  state: ConnectionState;
}

const connectionConfig: Record<ConnectionState, { label: string; color: string; bgColor: string }> = {
  connecting: { label: "Connecting...", color: "text-yellow-400", bgColor: "bg-yellow-500" },
  connected: { label: "Connected", color: "text-green-400", bgColor: "bg-green-500" },
  disconnected: { label: "Disconnected", color: "text-slate-400", bgColor: "bg-slate-500" },
  error: { label: "Connection Error", color: "text-red-400", bgColor: "bg-red-500" },
};

export function ConnectionStatus({ state }: ConnectionStatusProps) {
  const config = connectionConfig[state];

  return (
    <div className="flex items-center gap-2 text-sm">
      <motion.div
        className={`w-2 h-2 rounded-full ${config.bgColor}`}
        animate={state === "connecting" ? { opacity: [1, 0.5, 1] } : { opacity: 1 }}
        transition={{ duration: state === "connecting" ? 1.5 : 0, repeat: state === "connecting" ? Infinity : 0 }}
      />
      <span className={config.color}>{config.label}</span>
    </div>
  );
}