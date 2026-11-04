"use client";

import {
  CommunicationPanel,
  ConnectionStatus,
  VocabularyRail,
  WebcamPanel,
} from "@/components/realtime";
import { useRealtimeBridge } from "@/hooks/useRealtimeBridge";

function BrandMark() {
  return (
    <span
      className="flex h-10 w-10 items-center justify-center rounded-full border border-white/10 bg-white/[0.03]"
      aria-hidden="true"
    >
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none">
        <path
          d="M3 16.5c0-5 4-9 9-9s9 4 9 9"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          className="text-coral"
        />
        <circle cx="3" cy="16.5" r="1.6" fill="currentColor" className="text-mint" />
        <circle cx="21" cy="16.5" r="1.6" fill="currentColor" className="text-mint" />
      </svg>
    </span>
  );
}

export default function Home() {
  const {
    connectionState,
    currentSign,
    currentEmotion,
    currentIntent,
    confidence,
    activeSentence,
    finalizedSentences,
    sendFrame,
    clearHistory,
    speechEnabled,
    toggleSpeech,
    availableVoices,
    selectedVoiceName,
    setVoice,
    isSpeaking,
    cancel,
    replaySentence,
  } = useRealtimeBridge();

  return (
    <main className="min-h-screen bg-ink">
      <div className="mx-auto flex min-h-screen w-full max-w-[1440px] flex-col px-5 pb-10 sm:px-8">
        <header className="border-b border-white/10 py-5">
          <div className="mx-auto flex w-full max-w-[640px] flex-wrap items-center justify-between gap-x-6 gap-y-3 lg:max-w-none">
            <div className="flex items-center gap-3">
              <BrandMark />
              <div>
                <h1 className="font-display text-xl leading-none font-semibold tracking-[-0.02em] text-paper">
                  SignBridge
                </h1>
                <p className="mt-1.5 text-xs text-muted">
                  Sign to speech, in the moment
                </p>
              </div>
            </div>

            <ConnectionStatus state={connectionState} />
          </div>
        </header>

        <div className="grid flex-1 grid-cols-1 gap-8 pt-7 lg:grid-cols-[minmax(0,1.06fr)_minmax(0,0.94fr)] lg:grid-rows-[auto_1fr] lg:gap-x-10 lg:gap-y-8 lg:pt-9">
          <div className="mx-auto w-full max-w-[640px] lg:col-start-1 lg:row-start-1 lg:mx-0 lg:max-w-none">
            <WebcamPanel
              connectionState={connectionState}
              onSendFrame={sendFrame}
              sign={currentSign}
              confidence={confidence}
            />
          </div>

          <div className="mx-auto w-full max-w-[640px] lg:col-start-1 lg:row-start-2 lg:mx-0 lg:max-w-none">
            <VocabularyRail currentSign={currentSign} />
          </div>

          <div className="mx-auto w-full max-w-[640px] lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:mx-0 lg:max-w-none">
            <CommunicationPanel
              sign={currentSign}
              emotion={currentEmotion}
              intent={currentIntent}
              confidence={confidence}
              activeSentence={activeSentence}
              finalizedSentences={finalizedSentences}
              onClearHistory={clearHistory}
              speechEnabled={speechEnabled}
              onToggleSpeech={toggleSpeech}
              availableVoices={availableVoices}
              selectedVoiceName={selectedVoiceName}
              onSelectVoice={setVoice}
              onReplaySentence={replaySentence}
              isSpeaking={isSpeaking}
              onCancelSpeech={cancel}
            />
          </div>
        </div>

        <footer className="mt-12 border-t border-white/10 pt-4">
          <div className="mx-auto flex w-full max-w-[640px] flex-wrap items-center justify-between gap-2 text-xs text-muted lg:max-w-none">
            <p>Built with MediaPipe and PyTorch.</p>
            <p>Best in a well-lit room, facing the camera.</p>
          </div>
        </footer>
      </div>
    </main>
  );
}
