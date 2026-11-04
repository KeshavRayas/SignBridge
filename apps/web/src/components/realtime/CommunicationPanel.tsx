"use client";

import { LiveTranscript } from "./LiveTranscript";
import { TimelineHistory } from "./TimelineHistory";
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
    <div className="flex flex-col">
      <LiveTranscript
        sentence={activeSentence}
        sign={sign}
        confidence={confidence}
        emotion={emotion}
        intent={intent}
        speechEnabled={speechEnabled}
        onToggleSpeech={onToggleSpeech}
        availableVoices={availableVoices}
        selectedVoiceName={selectedVoiceName}
        onSelectVoice={onSelectVoice}
        isSpeaking={isSpeaking}
        onCancelSpeech={onCancelSpeech}
      />

      <TimelineHistory
        sentences={finalizedSentences}
        onClear={onClearHistory}
        onReplay={onReplaySentence}
      />
    </div>
  );
}
