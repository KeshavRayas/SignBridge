"use client";

import { Volume2, VolumeX, Volume1 } from "lucide-react";
import { EmotionBadge, LiveTranscript, TimelineHistory, VoiceSelector } from "./index";
import type { FinalizedSentence } from "@/types";
import type { SpeechVoice } from "@/hooks/useSpeech";

interface CommunicationPanelProps {
  sign: string;
  emotion: string;
  intent: string;
  confidence: number;
  activeSentence: string;
  finalizedSentences: FinalizedSentence[];
  onClearHistory: () => void;
  speechEnabled: boolean;
  onToggleSpeech: () => void;
  availableVoices: SpeechVoice[];
  selectedVoiceName: string;
  onSelectVoice: (name: string) => void;
  onReplaySentence: (sentence: FinalizedSentence) => void;
  isSpeaking: boolean;
  onCancelSpeech: () => void;
}

export function CommunicationPanel({
  sign,
  emotion,
  intent,
  confidence,
  activeSentence,
  finalizedSentences,
  onClearHistory,
  speechEnabled,
  onToggleSpeech,
  availableVoices,
  selectedVoiceName,
  onSelectVoice,
  onReplaySentence,
  isSpeaking,
  onCancelSpeech,
}: CommunicationPanelProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        {sign && (
          <div className="flex items-center gap-3">
            <span className="text-sm text-slate-400">Detected:</span>
            <span className="text-xl font-bold text-blue-400">{sign}</span>
          </div>
        )}
        <div className="flex items-center gap-2">
          {isSpeaking && (
            <button
              onClick={onCancelSpeech}
              className="p-2 rounded-lg bg-red-500/20 hover:bg-red-500/30 text-red-400 transition-colors"
              aria-label="Stop speech"
            >
              <VolumeX className="w-4 h-4" />
            </button>
          )}
          <button
            onClick={onToggleSpeech}
            className={`p-2 rounded-lg transition-colors ${
              speechEnabled
                ? "bg-blue-500/20 hover:bg-blue-500/30 text-blue-400"
                : "bg-slate-700 hover:bg-slate-600 text-slate-400"
            }`}
            aria-label={speechEnabled ? "Mute speech" : "Enable speech"}
          >
            {speechEnabled ? (
              <Volume2 className="w-4 h-4" />
            ) : (
              <VolumeX className="w-4 h-4" />
            )}
          </button>
          <EmotionBadge emotion={emotion} intent={intent} />
        </div>
      </div>

      {speechEnabled && (
        <div className="flex items-center gap-3 p-3 bg-slate-800/50 rounded-lg border border-slate-700">
          <Volume1 className="w-4 h-4 text-slate-400" />
          <div className="flex-1">
            <VoiceSelector
              voices={availableVoices}
              selectedVoice={selectedVoiceName}
              onSelectVoice={onSelectVoice}
              disabled={!speechEnabled}
            />
          </div>
        </div>
      )}

      <LiveTranscript
        sentence={activeSentence}
        sign={sign}
        confidence={confidence}
      />

      <TimelineHistory
        sentences={finalizedSentences}
        onClear={onClearHistory}
        onReplay={onReplaySentence}
      />
    </div>
  );
}