import math
import os
import time
from collections import Counter, deque
from typing import Optional

import mediapipe as mp
import numpy as np


class EmotionDetector:
    def __init__(self, debug_mode: bool = True, auto_calibrate: bool = False):
        self.debug_mode = debug_mode
        # Headless clients (e.g. the WebSocket service) cannot press the
        # interactive smile-calibration key, so finish calibration with the
        # default feature directions as soon as the neutral baseline is ready.
        self.auto_calibrate = auto_calibrate
        
        self.face_mesh = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        self.emo_history = deque(maxlen=3)
        self.conf_history = deque(maxlen=5)
        self.feature_history = deque(maxlen=5)
        
        self.last_face_time = 0.0
        self.FACE_TIMEOUT = 2.0
        self.MIN_EMOTION_SCORE = 0.30
        self.EMOTION_SWITCH_MARGIN = 0.08
        self.CONFIRM_DURATION = 0.3
        
        self.current_emotion = "neutral"
        self.current_confidence = 0.5
        self._emo_confirm_start = 0.0
        self._candidate_emotion = None
        
        # WEIGHT CONFIG
        self.HAPPY_WEIGHT = 1.2
        self.SAD_WEIGHT = 1.0
        self.ANGRY_WEIGHT = 1.0
        
        # CONTINUOUS SCORING CENTERS
        self.MOUTH_CORNER_Y_CENTER = 0.58
        self.MOUTH_WIDTH_BASELINE = 0.16
        self.EYEBROW_Y_BASELINE = 0.30
        
        # CONFIGURABLE THRESHOLDS
        self.MOUTH_CORNER_Y_HAPPY = 0.59
        self.MOUTH_CORNER_Y_SAD = 0.57
        self.MOUTH_WIDTH_HAPPY = 0.18
        self.EYEBROW_Y_ANGRY = 0.32
        
        self.MOUTH_LEFT = 61
        self.MOUTH_RIGHT = 291
        self.MOUTH_TOP = 13
        self.MOUTH_BOTTOM = 14
        self.LEFT_EYEBROW_INNER = 107
        self.RIGHT_EYEBROW_INNER = 336
        self.LEFT_EYE = 33
        self.RIGHT_EYE = 263
        
        self._face_detected = False
        self._landmark_indices = [61, 291, 13, 14, 107, 336, 33, 263]
        
        # Current feature values for delta observability
        self._current_mouth_width = 0.0
        self._current_mouth_corner_y = 0.0
        self._current_eyebrow_y = 0.0
        
        # BASELINE CALIBRATION
        self._baseline_mouth_corner_y = None
        self._baseline_mouth_width = None
        self._baseline_eyebrow_y = None
        self._calibration_frames = deque(maxlen=10)
        self._calibrated = False
        self._calibration_start_time = 0.0
        self._calibration_required_frames = 10
        
        # DIRECTION CALIBRATION (learn feature directions empirically)
        self._calibration_phase = "neutral"  # "neutral" | "smile" | "complete" | "none"
        self._smile_frames = deque(maxlen=10)
        self._direction_mc = -1  # default: lower y = smile (MediaPipe coordinate)
        self._direction_eb = 1   # default: higher y = angry
        self._direction_calibrated = False
        
        # Calibration complete flash
        self._calibration_complete_time = 0.0
        self.CALIBRATION_COMPLETE_DISPLAY_S = 1.5

        # DEBUG MODE FLAG (production-safe)
        self.DEBUG = os.environ.get("EMOTION_DEBUG", "0") == "1"
        if self.DEBUG:
            self.EMOTION_SWITCH_MARGIN = 0.02
            self.CONFIRM_DURATION = 0.10
            self.MIN_EMOTION_SCORE = 0.25
    
    def _distance(self, a, b) -> float:
        return math.sqrt((a.x - b.x)**2 + (a.y - b.y)**2)
    
    def _update_baseline(self, mouth_corner_y: float, mouth_width: float, eyebrow_y: float):
        if self._calibration_start_time == 0.0:
            self._calibration_start_time = self.last_face_time
        
        if not self._calibrated:
            self._calibration_frames.append((mouth_corner_y, mouth_width, eyebrow_y))
            
            if len(self._calibration_frames) >= self._calibration_required_frames:
                mc_vals = [f[0] for f in self._calibration_frames]
                mw_vals = [f[1] for f in self._calibration_frames]
                eb_vals = [f[2] for f in self._calibration_frames]
                
                self._baseline_mouth_corner_y = float(np.mean(mc_vals))
                self._baseline_mouth_width = float(np.mean(mw_vals))
                self._baseline_eyebrow_y = float(np.mean(eb_vals))
                self._calibrated = True
                
                if self.debug_mode:
                    print(f"[EMO] Calibrated: mc={self._baseline_mouth_corner_y:.3f} mw={self._baseline_mouth_width:.3f} eb={self._baseline_eyebrow_y:.3f}")
    
    def _get_delta(self, current: float, baseline: float) -> float:
        if baseline is None:
            return 0.0
        return current - baseline
    
    def recalibrate(self):
        self._calibration_frames.clear()
        self._baseline_mouth_corner_y = None
        self._baseline_mouth_width = None
        self._baseline_eyebrow_y = None
        self._calibrated = False
        self._calibration_start_time = 0.0
        
        # Reset direction calibration
        self._calibration_phase = "neutral"
        self._smile_frames.clear()
        self._direction_mc = -1
        self._direction_eb = 1
        self._direction_calibrated = False
        
        if self.debug_mode:
            print("[EMO] Recalibration triggered")
    
    def start_smile_calibration(self):
        """Start the smile calibration phase after neutral baseline is captured."""
        if self._calibrated and self._calibration_phase == "neutral":
            self._calibration_phase = "smile"
            self._smile_frames.clear()
            if self.debug_mode:
                print("[EMO] Starting smile calibration - smile now!")

    def complete_calibration(self, current_time: float = 0.0):
        """Finish calibration without smile samples, keeping default directions.

        Used by headless clients where nobody can perform the smile step.
        """
        if self._calibration_phase == "complete":
            return
        self._calibration_phase = "complete"
        self._calibration_complete_time = current_time if current_time > 0 else time.time()
        if self.debug_mode:
            print("[EMO] Calibration completed with default feature directions")

    def is_calibrating(self):
        """Return True if any calibration phase is active."""
        return not self._calibrated or self._calibration_phase in ("neutral", "smile")
    
    def _finish_direction_calibration(self, current_time: float = 0.0):
        """Compute direction from smile vs baseline samples."""
        if not self._smile_frames or not self._calibration_frames:
            return

        # Compute mean smile values
        smile_mc = np.mean([f[0] for f in self._smile_frames])
        smile_eb = np.mean([f[2] for f in self._smile_frames])

        # Compute mean baseline values
        baseline_mc = self._baseline_mouth_corner_y
        baseline_eb = self._baseline_eyebrow_y

        # Determine MC direction: positive delta = smile? (calibrate empirically)
        mc_delta = smile_mc - baseline_mc
        if abs(mc_delta) > 0.005:  # meaningful movement
            # If smile reduces MC (lower y), direction = -1
            # If smile increases MC (higher y), direction = +1
            self._direction_mc = -1 if mc_delta < 0 else 1
            self._direction_calibrated = True
            self._calibration_phase = "complete"
            self._calibration_complete_time = current_time if current_time > 0 else time.time()
            if self.debug_mode:
                print(f"[EMO] Direction calibrated: MC delta={mc_delta:+.4f} → direction={self._direction_mc}")
        else:
            # No clear direction - keep default
            if self.debug_mode:
                print(f"[EMO] Direction calibration unclear: MC delta={mc_delta:+.4f}, using default")
    
    def detect(self, face_results) -> tuple[Optional[str], float]:
        if not face_results.multi_face_landmarks:
            return None, 0.0
            
        landmarks = face_results.multi_face_landmarks[0].landmark
        
        face_scale = self._distance(landmarks[self.LEFT_EYE], landmarks[self.RIGHT_EYE])
        face_scale = max(face_scale, 1e-6)
        
        mouth_width = self._distance(landmarks[self.MOUTH_LEFT], landmarks[self.MOUTH_RIGHT]) / face_scale
        mouth_corner_y = (landmarks[self.MOUTH_LEFT].y + landmarks[self.MOUTH_RIGHT].y) / 2
        mouth_open = abs(landmarks[self.MOUTH_TOP].y - landmarks[self.MOUTH_BOTTOM].y) / face_scale
        
        left_eyebrow_y = landmarks[self.LEFT_EYEBROW_INNER].y
        right_eyebrow_y = landmarks[self.RIGHT_EYEBROW_INNER].y
        eyebrow_y = (left_eyebrow_y + right_eyebrow_y) / 2
        
        # Store current values for delta observability
        self._current_mouth_width = mouth_width
        self._current_mouth_corner_y = mouth_corner_y
        self._current_eyebrow_y = eyebrow_y
        
        self._update_baseline(mouth_corner_y, mouth_width, eyebrow_y)
        
        # Collect smile frames during direction calibration phase
        if self._calibration_phase == "smile":
            self._smile_frames.append((mouth_corner_y, mouth_width, eyebrow_y))
            if len(self._smile_frames) >= 8:
                self._finish_direction_calibration(time.time())
        
        if self._calibrated and self._baseline_mouth_corner_y is not None:
            delta_mc = self._get_delta(mouth_corner_y, self._baseline_mouth_corner_y)
            delta_mw = self._get_delta(mouth_width, self._baseline_mouth_width)
            delta_eb = self._get_delta(eyebrow_y, self._baseline_eyebrow_y)
            
            # Apply direction calibration to delta
            # Positive calibrated delta always = smile (regardless of raw direction)
            calibrated_delta_mc = delta_mc * self._direction_mc
            
            scores = {}
             
            # Happy: MC as PRIMARY, MW as SECONDARY (continuous, no hard gate)
            mc_component = np.clip(calibrated_delta_mc * 20, 0, 1)
            mw_component = np.clip(delta_mw * 3, 0, 1)
            happy_score = mc_component * 0.7 + mw_component * 0.3
            scores["happy"] = self.HAPPY_WEIGHT * np.clip(happy_score, 0, 1)
            
            # Sad: PRIMARY = MC corner drop, SECONDARY = EB raise
            if delta_mc < -0.01:
                sad_score = -delta_mc * 4
                if delta_eb > 0.01:
                    sad_score += delta_eb * 3
                scores["sad"] = self.SAD_WEIGHT * np.clip(sad_score, 0, 1)
            
            # Angry: PRIMARY = EB compression (lower), SECONDARY = tight lips (MW decrease)
            if delta_eb > 0.01:
                angry_score = delta_eb * 4
                if delta_mw < -0.01:
                    angry_score += abs(delta_mw) * 3  # tight lips
                scores["angry"] = self.ANGRY_WEIGHT * np.clip(angry_score, 0, 1)
        else:
            scores = {}
             
            if mouth_corner_y > self.MOUTH_CORNER_Y_SAD:
                happy_dist = mouth_corner_y - self.MOUTH_CORNER_Y_SAD
                width_bonus = max(0, mouth_width - self.MOUTH_WIDTH_BASELINE) * 2
                scores["happy"] = self.HAPPY_WEIGHT * np.clip(happy_dist * 3 + width_bonus, 0, 1)
             
            if mouth_corner_y < self.MOUTH_CORNER_Y_HAPPY:
                sad_dist = self.MOUTH_CORNER_Y_HAPPY - mouth_corner_y
                scores["sad"] = self.SAD_WEIGHT * np.clip(sad_dist * 3, 0, 1)
             
            if eyebrow_y > self.EYEBROW_Y_BASELINE:
                angry_dist = eyebrow_y - self.EYEBROW_Y_BASELINE
                narrow_penalty = max(0, 0.16 - mouth_width) * 2
                scores["angry"] = self.ANGRY_WEIGHT * np.clip(angry_dist * 3 + narrow_penalty, 0, 1)
        
        emotion = max(scores, key=scores.get) if scores else "neutral"
        confidence = scores.get(emotion, 0.30)

        # Neutral = absence of confident emotion
        if confidence < 0.20:
            return "neutral", 0.30

        if self.debug_mode:
            if "happy" in scores and 'mc_component' in dir():
                print(f"[EMO] d_mc={calibrated_delta_mc:.3f} d_mw={delta_mw:.3f} "
                      f"mc_comp={mc_component:.2f} mw_comp={mw_component:.2f} "
                      f"happy={scores['happy']:.2f}")
            print(f"[EMO] raw={emotion}({confidence:.2f}) mw={mouth_width:.2f} mc={mouth_corner_y:.2f} eb={eyebrow_y:.2f}")

        return emotion, confidence
    
    def update(self, rgb_frame, current_time: float, hand_velocity: float = 0.0) -> tuple[Optional[str], float]:
        if rgb_frame is None:
            return self.current_emotion, self.current_confidence

        results = self.face_mesh.process(rgb_frame)

        if results.multi_face_landmarks:
            self.last_face_time = current_time
            self._face_detected = True

            emo, conf = self.detect(results)

            if (
                self.auto_calibrate
                and self._calibrated
                and self._calibration_phase == "neutral"
            ):
                self.complete_calibration(current_time)
        else:
            self._face_detected = False

            if current_time - self.last_face_time > self.FACE_TIMEOUT:
                emo, conf = None, 0.0
            else:
                emo = self.current_emotion if self.current_emotion else "neutral"
                conf = self.current_confidence * 0.95

        # Suppress emotion during calibration - reset candidate state
        if self.is_calibrating():
            self._candidate_emotion = None
            self._emo_confirm_start = 0.0
            self.emo_history.clear()
            self.conf_history.clear()
            return None, 0.0

        # Check for calibration complete flash
        if self._calibration_complete_time > 0:
            if current_time - self._calibration_complete_time > self.CALIBRATION_COMPLETE_DISPLAY_S:
                self._calibration_complete_time = 0.0

        if emo:
            self.emo_history.append(emo)

        if conf > 0:
            self.conf_history.append(conf)
        
        if len(self.emo_history) > 0:
            recent = list(self.emo_history)[-2:]
            if len(recent) >= 2 and recent[-1] == recent[-2]:
                smoothed_emo = recent[-1]
            else:
                smoothed_emo = recent[-1] if recent else "neutral"
        else:
            smoothed_emo = "neutral"

        if self.debug_mode and emo:
            print(
                f"[EMO] raw={emo} smooth={smoothed_emo} "
                f"hist={list(self.emo_history)} "
                f"cur={self.current_emotion} "
                f"cand={self._candidate_emotion}"
            )
            
        if len(self.conf_history) > 0:
            smoothed_conf = sum(self.conf_history) / len(self.conf_history)
        else:
            smoothed_conf = conf if conf > 0 else 0.5
        
        if smoothed_emo != self.current_emotion and smoothed_emo:
            if self.current_emotion:
                if self.DEBUG:
                    margin = smoothed_conf - self.current_confidence
                    confirm_elapsed = current_time - self._emo_confirm_start if self._emo_confirm_start > 0 else 0
                    print(f"[EMO] TRANSITION: cur={self.current_emotion}({self.current_confidence:.2f}) "
                          f"cand={smoothed_emo}({smoothed_conf:.2f}) margin={margin:.2f} confirm={confirm_elapsed:.2f}s")
                
                # DEBUG MODE: bypass confidence margin, only use temporal confirmation
                if self.debug_mode and smoothed_emo != self.current_emotion:
                    if self._candidate_emotion != smoothed_emo:
                        self._candidate_emotion = smoothed_emo
                        self._emo_confirm_start = current_time
                    elif current_time - self._emo_confirm_start >= self.CONFIRM_DURATION:
                        self.current_emotion = smoothed_emo
                        self._candidate_emotion = None
                        self._emo_confirm_start = 0.0
                elif smoothed_conf > self.current_confidence + self.EMOTION_SWITCH_MARGIN:
                    if self._candidate_emotion != smoothed_emo:
                        self._candidate_emotion = smoothed_emo
                        self._emo_confirm_start = current_time
                    elif current_time - self._emo_confirm_start >= self.CONFIRM_DURATION:
                        self.current_emotion = smoothed_emo
                        self._candidate_emotion = None
                        self._emo_confirm_start = 0.0
            else:
                self.current_emotion = smoothed_emo
                self._candidate_emotion = smoothed_emo
                self._emo_confirm_start = current_time
                
        self.current_confidence = min(max(smoothed_conf, 0.0), 1.0)
        
        if self.debug_mode and self._face_detected:
            confirm_elapsed = current_time - self._emo_confirm_start if self._emo_confirm_start > 0 else 0
            print(f"[EMO] final={self.current_emotion} conf={self.current_confidence:.2f} cand={self._candidate_emotion} confirm={confirm_elapsed:.2f}s")
            
        return self.current_emotion, self.current_confidence
    
    def get_scores(self) -> dict:
        if len(self.conf_history) > 0:
            avg_conf = sum(self.conf_history) / len(self.conf_history)
        else:
            avg_conf = self.current_confidence
        return {
            "emotion": self.current_emotion,
            "confidence": avg_conf,
            "face_detected": self._face_detected,
            "candidate": self._candidate_emotion,
        }
    
    def get_debug_info(self) -> dict:
        return {
            "emotion": self.current_emotion,
            "confidence": self.current_confidence,
            "face_detected": self._face_detected,
            "history_len": len(self.emo_history),
            "confirm_start": self._emo_confirm_start,
            "candidate": self._candidate_emotion,
            "baseline_mc": self._baseline_mouth_corner_y,
            "baseline_mw": self._baseline_mouth_width,
            "baseline_eb": self._baseline_eyebrow_y,
            "current_mw": self._current_mouth_width,
            "current_mc": self._current_mouth_corner_y,
            "current_eb": self._current_eyebrow_y,
            "calibrated": self._calibrated,
            "calibration_progress": len(self._calibration_frames),
            "calibration_required": self._calibration_required_frames,
            "calibration_phase": self._calibration_phase,
            "direction_mc": self._direction_mc,
            "direction_calibrated": self._direction_calibrated,
            "smile_frames_collected": len(self._smile_frames),
            "calibration_complete_time": self._calibration_complete_time,
        }
    
    def reset(self):
        self.emo_history.clear()
        self.conf_history.clear()
        self.feature_history.clear()
        self.current_emotion = "neutral"
        self.current_confidence = 0.5
        self._face_detected = False
        self._emo_confirm_start = 0.0
        self._candidate_emotion = None