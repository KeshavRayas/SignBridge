"use client";

import { useState, useEffect, useRef } from "react";
import { Volume2, ChevronDown } from "lucide-react";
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
    (v) => v.name === selectedVoice || v.voiceURI === selectedVoice
  );

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") {
      setIsOpen(false);
    }
  };

  const filteredVoices = voices.filter((v) => v.lang.startsWith("en"));

  return (
    <div className="relative" ref={dropdownRef} onKeyDown={handleKeyDown}>
      <button
        type="button"
        onClick={() => !disabled && setIsOpen(!isOpen)}
        disabled={disabled}
        className="flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-800 border border-slate-600 hover:border-slate-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors min-w-[200px] focus:outline-none focus:ring-2 focus:ring-blue-500"
        aria-label="Select speech voice"
        aria-haspopup="listbox"
        aria-expanded={isOpen}
      >
        <Volume2 className="w-4 h-4 text-slate-400" />
        <span className="flex-1 text-left text-sm text-slate-200 truncate">
          {selectedVoiceData?.name || "Select voice..."}
        </span>
        <ChevronDown
          className={`w-4 h-4 text-slate-400 transition-transform ${
            isOpen ? "rotate-180" : ""
          }`}
        />
      </button>

      {isOpen && (
        <div
          className="absolute z-50 mt-1 w-full max-h-60 overflow-auto rounded-lg bg-slate-800 border border-slate-600 shadow-lg"
          role="listbox"
          aria-label="Voice options"
        >
          <div className="py-1">
            <button
              type="button"
              onClick={() => {
                onSelectVoice("");
                setIsOpen(false);
              }}
              className={`w-full px-3 py-2 text-left text-sm hover:bg-slate-700 transition-colors ${
                !selectedVoice ? "bg-slate-700 text-blue-400" : "text-slate-300"
              }`}
              role="option"
              aria-selected={!selectedVoice}
            >
              Default System Voice
            </button>
            {filteredVoices.map((voice) => (
              <button
                key={voice.voiceURI}
                type="button"
                onClick={() => {
                  onSelectVoice(voice.name);
                  setIsOpen(false);
                }}
                className={`w-full px-3 py-2 text-left text-sm hover:bg-slate-700 transition-colors ${
                  selectedVoice === voice.name
                    ? "bg-slate-700 text-blue-400"
                    : "text-slate-300"
                }`}
                role="option"
                aria-selected={selectedVoice === voice.name}
              >
                <span className="block truncate">{voice.name}</span>
                <span className="block text-xs text-slate-500">{voice.lang}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}