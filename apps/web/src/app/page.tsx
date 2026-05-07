"use client";

import { WebcamPanel, CommunicationPanel } from "@/components/realtime";
import { useRealtimeBridge } from "@/hooks/useRealtimeBridge";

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
    <main className="min-h-screen bg-slate-950 text-white">
      <div className="max-w-7xl mx-auto p-6 lg:p-8">
        <header className="text-center mb-8">
          <h1 className="text-4xl font-bold tracking-tight">SignBridge</h1>
          <p className="text-slate-400 mt-2">Real-time AI Sign Language Communication</p>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <div className="lg:col-span-2">
            <WebcamPanel
              connectionState={connectionState}
              onSendFrame={sendFrame}
            />
          </div>

          <div className="lg:col-span-3">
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

        <footer className="mt-12 text-center text-slate-500 text-sm">
          <p>Powered by AI • Gesture recognition + Emotion detection + Intent inference</p>
        </footer>
      </div>
    </main>
  );
}