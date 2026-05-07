export type ConnectionState = "connecting" | "connected" | "disconnected" | "error";

export type MessageType = "commit" | "finalize";

export interface CommitMessage {
  type: "commit";
  sign: string;
  confidence: number;
  sentence: string;
  emotion: string | null;
  intent: string | null;
}

export interface FinalizeMessage {
  type: "finalize";
  sentence: string;
  timestamp: number;
  emotion?: string;
  intent?: string;
}

export type WebSocketPayload = CommitMessage | FinalizeMessage;

export interface FinalizedSentence {
  sentence: string;
  timestamp: number;
  emotion?: string;
  intent?: string;
}

export interface LandmarkPoint {
  x: number;
  y: number;
  z: number;
}

export interface TranslationResult {
  sign: string;
  confidence: number;
  sentence: string;
}

export interface DetectResponse {
  sign: string;
  confidence: number;
  sentence: string;
}