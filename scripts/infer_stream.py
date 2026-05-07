import time
from collections import Counter, deque
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from ai.inference.pipeline import MediaPipeProcessor, ModelPipeline
from ai.emotion import EmotionDetector, IntentDetector
from ai.language import SentenceBuilder

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
# ========================
# UI Constants
# ========================
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
BLUE = (255, 0, 0)
RED = (0, 0, 255)
YELLOW = (0, 255, 255)

FONT_LARGE = 1.0
FONT_MEDIUM = 0.7
FONT_SMALL = 0.5

# Layout spacing
LINE_HEIGHT_LARGE = 40
LINE_HEIGHT_MEDIUM = 30
LINE_HEIGHT_SMALL = 22
PANEL_PADDING = 8
SECTION_GAP = 20

# Alpha blend overlay
OVERLAY_ALPHA = 0.6


# ========================
# UI Helpers
# ========================
def draw_panel(frame, x, y, w, h, color=WHITE, alpha=OVERLAY_ALPHA):
    """Draw a dark semi-transparent panel with optional colored border."""
    overlay = frame.copy()
    cv2.rectangle(overlay, (x, y), (x + w, y + h), (0, 0, 0), -1)
    cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 1)


def draw_status_badge(frame, x, y, text, color=GREEN):
    """Draw a small status indicator badge."""
    (text_w, text_h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, 1)
    pad = 4
    cv2.rectangle(frame, (x, y - text_h - pad), (x + text_w + pad * 2, y + pad), (0, 0, 0), -1)
    cv2.putText(frame, text, (x + pad, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, color, 1)


def draw_progress_bar(frame, x, y, progress, total, color=YELLOW, font_scale=FONT_MEDIUM):
    """Draw a text-based progress bar like ████░░ 6/10."""
    bars = int((progress / total) * 10) if total > 0 else 0
    bar_str = "█" * bars + "░" * (10 - bars)
    text = f"{bar_str} {progress}/{total}"
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, 1)


# ========================
# UI
# ========================
def draw_hand_overlay(
    frame: np.ndarray,
    hand_landmarks,
    hand_idx: int,
    handedness: str,
    prev_boxes: dict,
    label: "str | None" = None,
    conf: "float | None" = None,
) -> None:
    h, w, _ = frame.shape

    x_coords = [lm.x * w for lm in hand_landmarks.landmark]
    y_coords = [lm.y * h for lm in hand_landmarks.landmark]
    x_min, x_max = int(min(x_coords)), int(max(x_coords))
    y_min, y_max = int(min(y_coords)), int(max(y_coords))

    pad = 20
    x_min, y_min = max(0, x_min - pad), max(0, y_min - pad)
    x_max, y_max = min(w, x_max + pad), min(h, y_max + pad)

    key = hand_idx
    if key in prev_boxes:
        px_min, py_min, px_max, py_max = prev_boxes[key]
        alpha = 0.7
        x_min = int(alpha * px_min + (1 - alpha) * x_min)
        y_min = int(alpha * py_min + (1 - alpha) * y_min)
        x_max = int(alpha * px_max + (1 - alpha) * x_max)
        y_max = int(alpha * py_max + (1 - alpha) * y_max)
    prev_boxes[key] = (x_min, y_min, x_max, y_max)

    x_min, y_min = max(0, x_min), max(0, y_min)
    x_max, y_max = min(w, x_max), min(h, y_max)

    if x_max <= x_min or y_max <= y_min:
        return

    cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), (255, 255, 255), 2)

    mp_drawing.draw_landmarks(
        frame,
        hand_landmarks,
        mp_hands.HAND_CONNECTIONS,
        mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2, circle_radius=2),
        mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2),
    )

    y_text = max(30, y_min - 10)
    if label and conf is not None and conf > 0.5:
        text = f"{handedness} | {label} ({conf:.2f})"
    else:
        text = handedness
    (text_w, text_h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
    x_text = max(0, min(x_min, w - (text_w + 6)))
    cv2.rectangle(
        frame,
        (x_text, y_text - text_h - 5),
        (x_text + text_w + 5, y_text + 5),
        (0, 0, 0),
        -1,
    )
    cv2.putText(
        frame,
        text,
        (x_text, y_text),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2,
    )


# ========================
# Layered UI Functions
# ========================
def draw_primary_ui(frame, label, conf, emotion=None):
    """Top-left always-visible: gesture label, confidence, emotion with emoji."""
    x = 10
    y = LINE_HEIGHT_LARGE

    if conf > 0.7:
        color = GREEN
    elif conf > 0.5:
        color = WHITE
    else:
        color = RED

    cv2.putText(frame, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_LARGE, color, 2)

    y += LINE_HEIGHT_MEDIUM
    cv2.putText(frame, f"Confidence: {conf:.2f}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_MEDIUM, WHITE, 1)

    if emotion:
        y += LINE_HEIGHT_MEDIUM
        emoji_map = {"happy": "😊", "sad": "😢", "angry": "😠"}
        emoji = emoji_map.get(emotion, "")
        text = f"{emoji} {emotion}".strip()
        cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_MEDIUM, WHITE, 1)


def draw_status_ui(frame, fps, cam_active=True, ws_active=False):
    """Top-right compact indicators: FPS, CAM, WS."""
    h, w, _ = frame.shape
    x = w - 160
    y = LINE_HEIGHT_SMALL + 5

    draw_status_badge(frame, x, y, f"FPS: {fps:.1f}", WHITE)

    y += LINE_HEIGHT_SMALL + 4
    cam_color = GREEN if cam_active else RED
    draw_status_badge(frame, x, y, "CAM", cam_color)

    y += LINE_HEIGHT_SMALL + 4
    ws_color = GREEN if ws_active else RED
    draw_status_badge(frame, x, y, "WS", ws_color)


def draw_debug_ui(frame, debug_info, builder_state, confirm_time):
    """Toggle with 'd': MW/MC/EB, deltas, candidate, streak, freeze, etc."""
    x = 10
    y = 150

    if debug_info.get("calibrated"):
        baseline_mw = debug_info.get("baseline_mw", 0.0)
        current_mw = debug_info.get("current_mw", 0.0)
        baseline_mc = debug_info.get("baseline_mc", 0.0)
        current_mc = debug_info.get("current_mc", 0.0)
        baseline_eb = debug_info.get("baseline_eb", 0.0)
        current_eb = debug_info.get("current_eb", 0.0)

        delta_mw = current_mw - baseline_mw
        delta_mc = current_mc - baseline_mc
        delta_eb = current_eb - baseline_eb

        cv2.putText(frame, f"MW: {current_mw:.2f} d={delta_mw:+.2f}  MC: {current_mc:.2f} d={delta_mc:+.2f}",
                    (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, WHITE, 1)
        y += LINE_HEIGHT_SMALL
        cv2.putText(frame, f"EB: {current_eb:.2f} d={delta_eb:+.2f}",
                    (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, WHITE, 1)
        y += LINE_HEIGHT_SMALL

    candidate = debug_info.get("candidate")
    if candidate:
        cv2.putText(frame, f"CAND: {candidate}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, WHITE, 1)
        y += LINE_HEIGHT_SMALL

    if confirm_time > 0:
        cv2.putText(frame, f"CONFIRM: {confirm_time:.1f}s", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, WHITE, 1)
        y += LINE_HEIGHT_SMALL

    hist_len = debug_info.get("history_len", 0)
    cv2.putText(frame, f"hist: {hist_len}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, WHITE, 1)
    y += LINE_HEIGHT_SMALL

    streak = builder_state.get("streak", 0) if builder_state else 0
    frozen = builder_state.get("frozen", False) if builder_state else False

    streak_color = GREEN if streak >= 5 else WHITE
    cv2.putText(frame, f"STREAK: {streak}/5", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, streak_color, 1)
    y += LINE_HEIGHT_SMALL

    if frozen:
        cv2.putText(frame, "FROZEN", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, YELLOW, 1)
        y += LINE_HEIGHT_SMALL

    awaiting = builder_state.get("awaiting_release", False) if builder_state else False
    if awaiting:
        cv2.putText(frame, "AWAITING RELEASE", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, YELLOW, 1)


def draw_calibration_ui(frame, debug_info):
    """Bottom-left calibration UI, only visible during calibration."""
    h, _, _ = frame.shape
    x = 10
    y = h - 60

    phase = debug_info.get("calibration_phase", "none")
    progress = debug_info.get("calibration_progress", 0)
    required = debug_info.get("calibration_required", 10)
    calibrated = debug_info.get("calibrated", False)
    direction_calibrated = debug_info.get("direction_calibrated", False)
    cal_complete_time = debug_info.get("calibration_complete_time", 0.0)

    # Show calibration complete flash for 1-2 seconds
    if cal_complete_time > 0:
        elapsed = time.time() - cal_complete_time
        if elapsed < 1.5:
            cv2.putText(frame, "✓ Calibration Complete", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_MEDIUM, GREEN, 2)
            return
        else:
            return

    if calibrated and direction_calibrated:
        return

    if phase == "neutral":
        cv2.putText(frame, "CALIBRATING NEUTRAL FACE", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_MEDIUM, YELLOW, 1)
        y += LINE_HEIGHT_MEDIUM
        draw_progress_bar(frame, x, y, progress, required, YELLOW)
        y += LINE_HEIGHT_MEDIUM
        cv2.putText(frame, "Keep neutral expression, avoid smiling", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_SMALL, WHITE, 1)
    elif phase == "smile":
        cv2.putText(frame, "STEP 2: BIG SMILE NOW!", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_MEDIUM, GREEN, 2)
        y += LINE_HEIGHT_MEDIUM
        smile_progress = debug_info.get("smile_frames_collected", 0)
        draw_progress_bar(frame, x, y, smile_progress, 8, GREEN)
    elif phase == "complete" and not direction_calibrated:
        cv2.putText(frame, "CALIBRATING DIRECTION...", (x, y), cv2.FONT_HERSHEY_SIMPLEX, FONT_MEDIUM, YELLOW, 1)


def draw_ui(frame, label, conf, fps, emotion=None, show_debug=False,
            debug_info=None, builder_state=None, confirm_time=0.0):
    """Thin dispatcher for layered UI."""
    draw_primary_ui(frame, label, conf, emotion)

    if debug_info:
        calibrated = debug_info.get("calibrated", False)
        direction_calibrated = debug_info.get("direction_calibrated", False)
        if not (calibrated and direction_calibrated):
            draw_calibration_ui(frame, debug_info)

    if show_debug and debug_info:
        draw_debug_ui(frame, debug_info, builder_state or {}, confirm_time)

    draw_status_ui(frame, fps, True, False)


def main() -> None:
    model = ModelPipeline.get_instance(str(Path(__file__).parent.parent / "models" / "best_model.pt"))
    idx_to_label = model.idx_to_label

    # Initialize hybrid pipeline agents
    emotion_detector = EmotionDetector(debug_mode=True)
    intent_detector = IntentDetector()
    sentence_builder = SentenceBuilder()

    # Timing constants
    EMOTION_STRIDE = 10
    PREVIEW_INTERVAL = 0.5

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Camera not accessible")
        return

    for _ in range(10):
        cap.read()

    frame_buffer = deque(maxlen=30)
    history = deque(maxlen=9)
    conf_hist = deque(maxlen=9)
    frame_count = 0
    last_stable_label = None
    prev_time = 0.0
    no_hand_count = 0
    show_idx = False
    show_debug = False
    prev_boxes = {}
    label = "Detecting..."
    conf = 0.0

    stride = 2
    no_hand_grace = 10
    min_conf_lock = 0.6

    # Hand velocity tracking
    hand_velocity = 0.0
    prev_hand_position = None

    # Preview throttling
    last_preview_time = 0.0
    current_emotion = "neutral"
    current_intent = None
    current_emotion_conf = 0.5

    mp_processor = MediaPipeProcessor(max_num_hands=2)

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        curr_time = time.time()
        if prev_time == 0:
            fps = 0.0
        else:
            fps = 1.0 / (curr_time - prev_time + 1e-6)
        prev_time = curr_time

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        hand_data = mp_processor.extract(rgb)
        results = mp_processor.last_results

        hand_detected = bool(results and results.multi_hand_landmarks)
        if hand_detected:
            no_hand_count = 0
        else:
            no_hand_count += 1

        if not hand_detected:
            prev_boxes.clear()
            if no_hand_count >= no_hand_grace:
                frame_buffer.clear()
                history.clear()
                conf_hist.clear()
                last_stable_label = None
                status = "Detecting..."
            else:
                status = "Hold still..."

            label = last_stable_label or "Detecting..."
            conf = 0.0
            current_emotion = current_emotion or "neutral"
            current_emotion_conf = current_emotion_conf if current_emotion_conf > 0 else 0.5
            draw_ui(frame, label, conf, fps, current_emotion, show_debug)
            cv2.imshow("SignBridge", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if key == ord("r"):
                frame_buffer.clear()
                history.clear()
                conf_hist.clear()
                last_stable_label = None
                emotion_detector.reset()
                intent_detector.reset()
                sentence_builder.reset()
            if key == ord("c"):
                emotion_detector.recalibrate()
            if key == ord("s"):
                emotion_detector.start_smile_calibration()
            if key == ord("i"):
                show_idx = not show_idx
            if key == ord("d"):
                show_debug = not show_debug
            continue

        frame_buffer.append(hand_data)
        frame_count += 1

        label = "Detecting..."
        conf = 0.0
        status = "Detecting..."

        if len(frame_buffer) >= 30:
            if frame_count % stride == 0:
                sequence = np.array(frame_buffer)
                pred_result = model.predict(sequence)
                lstm_label = pred_result["sign"]
                lstm_conf = pred_result["confidence"]
                history.append(lstm_label)
                conf_hist.append(lstm_conf)

            smoothed_label = Counter(history).most_common(1)[0][0] if history else "Detecting..."

            if conf_hist:
                smoothed_conf = sum(conf_hist) / len(conf_hist)
            else:
                smoothed_conf = 0.0

            if smoothed_conf > 0.7:
                label = smoothed_label
                conf = smoothed_conf
                last_stable_label = label
                status = "Stable"
            elif smoothed_conf > min_conf_lock:
                label = smoothed_label
                conf = smoothed_conf
                status = "Stabilizing..."
            elif last_stable_label is not None:
                label = last_stable_label
                conf = smoothed_conf * 0.9
                status = "Holding..."
            else:
                label = "Detecting..."
                conf = smoothed_conf
                status = "Low confidence"

        # Compute hand velocity for intent detection
        current_hand_position = hand_data[8].copy() if hand_detected else None
        if prev_hand_position is not None and current_hand_position is not None:
            hand_velocity = float(np.linalg.norm(current_hand_position - prev_hand_position))
        else:
            hand_velocity = 0.0
        prev_hand_position = current_hand_position

        # Update emotion detection (every EMOTION_STRIDE frames)
        if frame_count % EMOTION_STRIDE == 0:
            current_emotion, current_emotion_conf = emotion_detector.update(rgb, curr_time, hand_velocity)
            current_intent = intent_detector.infer(hand_velocity)

        # Update sentence builder and check for commits
        commit_result = sentence_builder.update(
            label if label != "Detecting..." else None,
            conf,
            current_emotion,
            current_intent,
            curr_time
        )

        if commit_result:
            print(f"[COMMIT] {commit_result['sentence']}")
        
        # Get builder state for overlay
        builder_state = sentence_builder.get_snapshot()
        streak = builder_state.get("streak", 0)
        frozen = builder_state.get("frozen", False)
        
        # Builder state instrumentation
        if frame_count % 30 == 0:
            print(f"[BUILDER] frozen={frozen} streak={streak} current={builder_state.get('current_sign')} last_committed={sentence_builder.last_committed_sign}")

        # Preview updates (throttled)
        if curr_time - last_preview_time > PREVIEW_INTERVAL and label != "Detecting...":
            preview_data = {
                "version": 1,
                "type": "preview",
                "gesture": label,
                "emotion": current_emotion,
                "intent": current_intent,
                "confidence": round(conf, 2),
            }
            last_preview_time = curr_time

        if results.multi_hand_landmarks and results.multi_handedness:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                if i >= len(results.multi_handedness):
                    continue
                handedness = results.multi_handedness[i].classification[0].label
                if i == 0 and conf > 0.5:
                    draw_hand_overlay(
                        frame,
                        hand_landmarks,
                        i,
                        handedness,
                        prev_boxes,
                        label,
                        conf,
                    )
                else:
                    draw_hand_overlay(
                        frame,
                        hand_landmarks,
                        i,
                        handedness,
                        prev_boxes,
                    )

        active_keys = (
            set(range(len(results.multi_hand_landmarks)))
            if results.multi_hand_landmarks
            else set()
        )
        for k in list(prev_boxes.keys()):
            if k not in active_keys:
                prev_boxes.pop(k, None)

        debug_info = emotion_detector.get_debug_info()
        builder_state = sentence_builder.get_snapshot()
        confirm_time = (
            curr_time - debug_info.get("confirm_start", 0.0)
            if debug_info.get("confirm_start", 0.0) > 0
            else 0.0
        )
        draw_ui(
            frame,
            label,
            conf,
            fps,
            current_emotion,
            show_debug,
            debug_info,
            builder_state,
            confirm_time,
        )

        cv2.imshow("SignBridge", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break
        if key == ord("r"):
            frame_buffer.clear()
            history.clear()
            conf_hist.clear()
            last_stable_label = None
        if key == ord("c"):
            emotion_detector.recalibrate()
        if key == ord("s"):
            emotion_detector.start_smile_calibration()
        if key == ord("i"):
            show_idx = not show_idx
        if key == ord("d"):
            show_debug = not show_debug

    cap.release()
    mp_processor.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
