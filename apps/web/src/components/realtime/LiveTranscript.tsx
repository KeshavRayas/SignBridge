"use client";

import { motion, AnimatePresence } from "framer-motion";
import { Card } from "@/components/ui/card";

interface LiveTranscriptProps {
  sentence: string;
  sign: string;
  confidence: number;
}

export function LiveTranscript({ sentence, sign, confidence }: LiveTranscriptProps) {
  const confidencePercent = (confidence * 100).toFixed(0);

  return (
    <Card className="p-6 bg-slate-900/80 border-slate-700">
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-medium text-slate-300">Live Transcript</h2>
          {sign && (
            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-500">Confidence</span>
              <span className="text-sm font-semibold text-slate-300">{confidencePercent}%</span>
            </div>
          )}
        </div>

        <AnimatePresence mode="wait">
          {sentence ? (
            <motion.div
              key={sentence}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
            >
              <p className="text-2xl font-semibold text-white leading-relaxed min-h-[3rem]">
                {sentence}
                <motion.span
                  animate={{ opacity: [1, 0] }}
                  transition={{ duration: 0.8, repeat: Infinity, repeatType: "reverse" }}
                  className="inline-block w-0.5 h-8 bg-blue-400 ml-1 align-middle"
                />
              </p>
            </motion.div>
          ) : (
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-xl text-slate-500 italic min-h-[3rem] flex items-center"
            >
              Waiting for signs...
            </motion.p>
          )}
        </AnimatePresence>

        {sign && (
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="flex items-center gap-3 pt-2 border-t border-slate-700/50"
          >
            <span className="text-sm text-slate-400">Current sign:</span>
            <span className="text-lg font-bold text-blue-400">{sign}</span>
          </motion.div>
        )}
      </div>
    </Card>
  );
}