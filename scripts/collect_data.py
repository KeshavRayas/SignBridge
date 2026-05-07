import json
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np


WORDS = ["HELLO", "HELP", "WATER", "THANKS", "YES", "NO"]
DATASET_DIR = Path("ai/datasets")
SEQUENCE_LENGTH = 30
VALID_FRAME_THRESHOLD = 15


def ensure_dataset_structure(base_dir: Path, words: list[str]) -> dict[str, int]:
    base_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    for word in words:
        word_dir = base_dir / word
        word_dir.mkdir(parents=True, exist_ok=True)
        sample_indices = []
        for entry in word_dir.iterdir():
            if entry.is_dir() and entry.name.startswith("sample_"):
                try:
                    sample_indices.append(int(entry.name.split("_")[-1]))
                except ValueError:
                    continue
        counts[word] = max(sample_indices, default=-1) + 1
    return counts


def normalize_landmarks_3d(hand_landmarks) -> np.ndarray:
    landmarks = hand_landmarks.landmark
    base = landmarks[0]
    normalized = np.zeros((21, 3), dtype=np.float32)
    for i, lm in enumerate(landmarks):
        normalized[i] = [
            lm.x - base.x,
            lm.y - base.y,
            lm.z - base.z,
        ]
    return normalized


def save_sequence(base_dir: Path, word: str, sequence: np.ndarray, sample_idx: int, valid_frames: int) -> None:
    sample_dir = base_dir / word / f"sample_{sample_idx:03d}"
    sample_dir.mkdir(parents=True, exist_ok=False)
    np.save(sample_dir / "landmarks.npy", sequence)
    with open(sample_dir / "label.txt", "w", encoding="utf-8") as f:
        f.write(word.upper())
    meta = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "valid_frames": valid_frames,
    }
    with open(sample_dir / "meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)


def draw_overlay(frame, word: str, count: int, status: str, recording: bool, valid_frames: int) -> None:
    cv2.putText(frame, f"Word: {word}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (20, 200, 20), 2)
    cv2.putText(frame, f"Samples: {count}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 200, 20), 2)
    cv2.putText(frame, "R=Record  N=Next  Q=Quit", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
    cv2.putText(frame, status, (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
    if recording:
        cv2.putText(frame, f"Recording... valid {valid_frames}/{SEQUENCE_LENGTH}", (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)


def main() -> None:
    sample_counts = ensure_dataset_structure(DATASET_DIR, WORDS)
    cooldown_until = 0.0
    record_start_time = None
    DELAY_SECONDS = 3
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam")

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    buffer = deque(maxlen=SEQUENCE_LENGTH)
    valid_frames = 0
    recording = False
    status = "Idle"
    word_index = 0

    with mp_hands.Hands(
        model_complexity=0,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    ) as hands:
        while True:
            ok, frame = cap.read()
            if time.time() < cooldown_until:
                current_word = WORDS[word_index]
                draw_overlay(frame, current_word, sample_counts[current_word], status, False, valid_frames)
                cv2.imshow("SignBridge Data Collection", frame)
                cv2.waitKey(1)
                continue 
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            frame_data = np.zeros((42, 3), dtype=np.float32)
            has_hand = False

            if results.multi_hand_landmarks and results.multi_handedness:
                left_landmark = None
                right_landmark = None

                for handedness, hand_landmarks in zip(
                    results.multi_handedness,
                    results.multi_hand_landmarks,
                ):
                    label = handedness.classification[0].label
                    if label == "Left" and left_landmark is None:
                        left_landmark = hand_landmarks
                    elif label == "Right" and right_landmark is None:
                        right_landmark = hand_landmarks

                if left_landmark is not None:
                    frame_data[0:21] = normalize_landmarks_3d(left_landmark)
                    has_hand = True
                    mp_drawing.draw_landmarks(frame, left_landmark, mp_hands.HAND_CONNECTIONS)

                if right_landmark is not None:
                    frame_data[21:42] = normalize_landmarks_3d(right_landmark)
                    has_hand = True
                    mp_drawing.draw_landmarks(frame, right_landmark, mp_hands.HAND_CONNECTIONS)
            
            if record_start_time is not None:
                if time.time() >= record_start_time:
                    recording = True
                    record_start_time = None
                    status = "Recording"

            if recording:
                buffer.append(frame_data)
                if has_hand:
                    valid_frames += 1

                if len(buffer) == SEQUENCE_LENGTH:
                    if valid_frames >= VALID_FRAME_THRESHOLD:
                        sequence = np.stack(buffer, axis=0)
                        word = WORDS[word_index]
                        sample_idx = sample_counts[word]
                        save_sequence(DATASET_DIR, word, sequence, sample_idx, valid_frames)
                        sample_counts[word] += 1
                        status = f"Saved: sample_{sample_idx:03d}"
                        cooldown_until = time.time() + 1.5
                    else:
                        status = "Insufficient valid frames"

                    buffer.clear()
                    valid_frames = 0
                    recording = False

            current_word = WORDS[word_index]
            draw_overlay(frame, current_word, sample_counts[current_word], status, recording, valid_frames)

            cv2.imshow("SignBridge Data Collection", frame)
            time.sleep(0.03)  # ~30 FPS cap
            key = cv2.waitKey(1) & 0xFF

            if key in (ord("q"), ord("Q")):
                break
            if key in (ord("n"), ord("N")):
                word_index = (word_index + 1) % len(WORDS)
                buffer.clear()
                valid_frames = 0
                recording = False
                status = "Idle"
            if key in (ord("r"), ord("R")) and record_start_time is None and not recording:
                buffer.clear()
                valid_frames = 0
                recording = False
                record_start_time = time.time() + DELAY_SECONDS
                status = "Waiting..."

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
