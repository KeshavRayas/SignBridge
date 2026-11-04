"use client";

import { useEffect, useRef, useState } from "react";
import { ChevronDown, Volume2 } from "lucide-react";
import type { SpeechVoice } from "@/hooks/useSpeech";

interface VoiceSelectorProps {
  voices: SpeechVoice[];
  selectedVoice: string;
  onSelectVoice: (name: string) => void;
  disabled?: boolean;
}

export function VoiceSelector({
  voices,
  selectedVoice,
  onSelectVoice,
  disabled,
}: VoiceSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const selectedVoiceData = voices.find(
    (voice) => voice.name === selectedVoice || voice.voiceURI === selectedVoice
  );

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === "Escape") setIsOpen(false);
  };

  const englishVoices = voices.filter((voice) => voice.lang.startsWith("en"));

  return (
    <div
      className="relative w-full sm:w-auto"
      ref={dropdownRef}
      onKeyDown={handleKeyDown}
    >
      <button
        type="button"
        onClick={() => !disabled && setIsOpen(!isOpen)}
        disabled={disabled}
        className="flex h-9 w-full items-center gap-2 rounded-lg border border-paperink/15 bg-paperink/[0.02] px-3 text-xs text-paperink/70 transition-colors hover:bg-paperink/[0.05] disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto sm:min-w-[200px]"
        aria-label="Select speech voice"
        aria-haspopup="listbox"
        aria-expanded={isOpen}
      >
        <Volume2 className="h-3.5 w-3.5 shrink-0 text-paperink/40" />
        <span className="flex-1 truncate text-left">
          {selectedVoiceData?.name || "System voice"}
        </span>
        <ChevronDown
          className={`h-3.5 w-3.5 shrink-0 text-paperink/40 transition-transform ${
            isOpen ? "rotate-180" : ""
          }`}
        />
      </button>

      {isOpen && (
        <div
          className="absolute right-0 z-50 mt-1.5 max-h-64 w-full overflow-auto rounded-xl border border-paperink/15 bg-[#f5efe1] p-1 shadow-[0_18px_40px_-16px_rgba(0,0,0,0.5)] sm:w-72"
          role="listbox"
          aria-label="Voice options"
        >
          <button
            type="button"
            onClick={() => {
              onSelectVoice("");
              setIsOpen(false);
            }}
            className={`w-full rounded-lg px-3 py-2 text-left text-sm transition-colors ${
              !selectedVoice
                ? "bg-coral/15 text-paperink"
                : "text-paperink/70 hover:bg-paperink/[0.06]"
            }`}
            role="option"
            aria-selected={!selectedVoice}
          >
            Default system voice
          </button>
          {englishVoices.map((voice) => (
            <button
              key={voice.voiceURI}
              type="button"
              onClick={() => {
                onSelectVoice(voice.name);
                setIsOpen(false);
              }}
              className={`w-full rounded-lg px-3 py-2 text-left text-sm transition-colors ${
                selectedVoice === voice.name
                  ? "bg-coral/15 text-paperink"
                  : "text-paperink/70 hover:bg-paperink/[0.06]"
              }`}
              role="option"
              aria-selected={selectedVoice === voice.name}
            >
              <span className="block truncate">{voice.name}</span>
              <span className="block text-xs text-paperink/55">{voice.lang}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
