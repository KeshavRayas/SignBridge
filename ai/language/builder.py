from collections import deque
from typing import Optional
import time


class SentenceBuilder:
    def __init__(self):
        self.active_sentence = ""
        self.history = []
        self.last_committed_sign = None
        self.last_committed_emotion = None
        self.last_committed_intent = None
        self.last_commit_time = 0.0
        
        # STABILIZATION THRESHOLDS - STRICT FIRST
        self.STABLE_DURATION = 0.8
        self.MIN_COMMIT_CONFIDENCE = 0.80
        self.COMMIT_COOLDOWN = 1.0
        self.SENTENCE_TIMEOUT = 2.5
        self.MAX_SENTENCE_LENGTH = 50
        
        # GESTURE STREAK VALIDATION
        self.MIN_GESTURE_STREAK = 5
        self.COMMIT_FREEZE_WINDOW = 2.0
        self.REPEAT_SUPPRESSION_WINDOW = 5.0
        
        self._current_sign = None
        self._stable_start_time = None
        self._sign_confidence = 0.0
        self._already_committed = False
        
        # Streak tracking
        self._prediction_streak = 0
        self._last_prediction = None
        self._freeze_until = 0.0
        
        # RELEASE GATING: prevent same gesture repeat commits
        self._last_committed_gesture = None
        self._awaiting_release = False
        
        self.GESTURE_TO_PHRASE = {
            "HELLO": "Hello",
            "THANKS": "thank you",
            "YES": "yes",
            "NO": "no",
            "HELP": "help me",
            "WATER": "water",
            "PLEASE": "please",
            "SORRY": "sorry",
            "GOOD": "good",
            "BAD": "bad",
        }
        
        # Use ASCII fallbacks for emojis to avoid encoding issues on Windows console
        self._EMOJI_MAP = {
            "happy": "",
            "sad": "",
            "angry": "",
        }

    def update(
        self,
        gesture: Optional[str],
        confidence: float,
        emotion: Optional[str] = None,
        intent: Optional[str] = None,
        current_time: float = 0.0
    ) -> Optional[dict]:
        # Check freeze window
        if current_time < self._freeze_until:
            return None
            
        if not gesture or gesture == "Detecting..." or gesture == "UNKNOWN":
            self._current_sign = None
            self._stable_start_time = None
            self._prediction_streak = 0
            self._last_prediction = None
            return None
        
        # Track prediction streak (only when not awaiting release)
        if not self._awaiting_release:
            if gesture == self._last_prediction:
                self._prediction_streak += 1
            else:
                self._prediction_streak = 1
                self._last_prediction = gesture
        
        # RELEASE GATING: if awaiting release, check for gesture change
        if self._awaiting_release:
            if gesture != self._last_committed_gesture:
                self._awaiting_release = False  # gesture released
                self._prediction_streak = 1  # reset for new gesture
                self._last_prediction = gesture
            else:
                # Same gesture still showing - block commit
                return None
        
        # Check streak minimum
        if self._prediction_streak < self.MIN_GESTURE_STREAK:
            return None
        
        # Check confidence threshold
        if confidence < self.MIN_COMMIT_CONFIDENCE:
            return None
            
        if gesture == self._current_sign:
            if self._stable_start_time is None:
                self._stable_start_time = current_time
                self._sign_confidence = confidence
                self._already_committed = False
            stable_duration = current_time - self._stable_start_time
            
            # Only commit once per stable gesture
            if stable_duration >= self.STABLE_DURATION and not self._already_committed:
                self._already_committed = True
                return self._commit(
                    gesture, emotion, intent, current_time
                )
        else:
            self._current_sign = gesture
            self._stable_start_time = None
            self._sign_confidence = confidence
            self._already_committed = False
            
        return None
    
    def _commit(
        self,
        gesture: str,
        emotion: Optional[str],
        intent: Optional[str],
        current_time: float
    ) -> Optional[dict]:
        # Freeze window check - no commits during freeze
        if current_time < self._freeze_until:
            return None
            
        # Repeat suppression - ignore same gesture within window
        if (
            gesture == self.last_committed_sign
            and current_time - self.last_commit_time < self.REPEAT_SUPPRESSION_WINDOW
        ):
            return None
        
        # Cooldown check
        if (
            gesture == self.last_committed_sign
            and current_time - self.last_commit_time < self.COMMIT_COOLDOWN
        ):
            return None
                
        phrase = self.GESTURE_TO_PHRASE.get(gesture, gesture.lower())
        
        # Use ASCII fallbacks - frontend will add proper emojis
        emotion_marker = self._EMOJI_MAP.get(emotion, "") if emotion else ""
        
        punctuation = ""
        if intent == "urgent":
            punctuation = "!"
        elif intent == "polite":
            punctuation = "."
        else:
            punctuation = ","
        
        if self.active_sentence:
            new_sentence = f"{self.active_sentence} {phrase}{emotion_marker}{punctuation}"
        else:
            new_sentence = f"{phrase}{emotion_marker}{punctuation}"
        
        self.active_sentence = new_sentence
        self.last_committed_sign = gesture
        self.last_committed_emotion = emotion
        self.last_committed_intent = intent
        self.last_commit_time = current_time
        
        # Set freeze window after commit
        self._freeze_until = current_time + self.COMMIT_FREEZE_WINDOW
        
        # RELEASE GATING: mark as awaiting release to prevent same-gesture repeat
        self._last_committed_gesture = gesture
        self._awaiting_release = True
        
        self.history.append({
            "sentence": new_sentence,
            "emotion": emotion,
            "intent": intent,
            "timestamp": current_time,
        })
        
        if len(self.history) > 10:
            self.history = self.history[-10:]
        
        # Clear current tracking after commit
        self._current_sign = None
        self._stable_start_time = None
        self._prediction_streak = 0
        
        return {
            "type": "commit",
            "sentence": new_sentence,
            "emotion": emotion,
            "intent": intent,
            "timestamp": current_time,
        }
    
    def should_finalize(self, current_time: float) -> bool:
        if not self.active_sentence:
            return False
        
        if current_time - self.last_commit_time > self.SENTENCE_TIMEOUT:
            return True
        
        if len(self.active_sentence) >= self.MAX_SENTENCE_LENGTH:
            return True
        
        return False
    
    def finalize(self, current_time: float) -> Optional[dict]:
        if not self.active_sentence:
            return None
            
        result = {
            "type": "finalize",
            "sentence": self.active_sentence,
            "timestamp": current_time,
            "emotion": self.last_committed_emotion,
            "intent": self.last_committed_intent,
        }

        self.active_sentence = ""
        self._current_sign = None
        self._stable_start_time = None
        
        return result
    
    def reset(self):
        self.active_sentence = ""
        self.history.clear()
        self.last_committed_sign = None
        self.last_committed_emotion = None
        self.last_committed_intent = None
        self.last_commit_time = 0.0
        self._current_sign = None
        self._stable_start_time = None
        self._sign_confidence = 0.0
        self._prediction_streak = 0
        self._last_prediction = None
        self._freeze_until = 0.0
        self._last_committed_gesture = None
        self._awaiting_release = False

    def get_snapshot(self) -> dict:
        frozen = False
        try:
            frozen = time.time() < self._freeze_until
        except:
            pass
        return {
            "active_sentence": self.active_sentence,
            "history": self.history.copy(),
            "current_sign": self._current_sign,
            "stable": self._stable_start_time is not None,
            "streak": self._prediction_streak,
            "frozen": frozen,
            "awaiting_release": self._awaiting_release,
            "last_committed_gesture": self._last_committed_gesture,
        }

    def get_status(self) -> dict:
        return {
            "frozen": time.time() < self._freeze_until if hasattr(self, '_freeze_until') else False,
            "streak": self._prediction_streak,
            "last_sign": self.last_committed_sign,
            "awaiting_release": self._awaiting_release,
        }