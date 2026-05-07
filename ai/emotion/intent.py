from collections import deque
from typing import Optional


class IntentDetector:
    def __init__(self):
        self.velocity_history = deque(maxlen=30)
        
        # CORRECTED: Much lower thresholds for per-frame velocity
        # These will need calibration but start very permissive
        self.LOW_SPEED_THRESHOLD = 0.005   # Was 0.02
        self.HIGH_SPEED_THRESHOLD = 0.025  # Was 0.15
        
        self.current_intent = None
        self._baseline_collected = False
        self._baseline = 0.0
        
    def infer(self, hand_velocity: float) -> Optional[str]:
        if hand_velocity is None or hand_velocity < 0:
            return self.current_intent
            
        self.velocity_history.append(hand_velocity)
        
        # Collect baseline from first 15 readings
        if len(self.velocity_history) < 15:
            return self.current_intent
        
        if not self._baseline_collected:
            self._baseline = sum(list(self.velocity_history)[:15]) / 15
            self._baseline_collected = True
            if self._baseline > 0:
                print(f"[INTENT] Baseline calibrated: {self._baseline:.4f}")
        
        # Use adaptive thresholds based on baseline
        adaptive_low = max(self.LOW_SPEED_THRESHOLD, self._baseline * 0.5)
        adaptive_high = max(self.HIGH_SPEED_THRESHOLD, self._baseline * 2.0)
        
        current_vel = hand_velocity
        
        # Polite: very slow movement
        if current_vel < adaptive_low:
            intent = "polite"
        # Urgent: fast movement (spike above baseline)
        elif current_vel > adaptive_high:
            intent = "urgent"
        else:
            intent = None
            
        if intent != self.current_intent:
            self.current_intent = intent
            if intent:
                print(f"[INTENT] Intent changed: {intent} vel={current_vel:.4f}")
            
        return self.current_intent
    
    def get_stats(self) -> dict:
        if len(self.velocity_history) < 5:
            return {"velocities": [], "baseline": 0}
        
        recent = list(self.velocity_history)[-10:]
        return {
            "velocities": recent,
            "avg": sum(recent) / len(recent),
            "max": max(recent),
            "min": min(recent),
            "baseline": self._baseline,
        }
    
    def reset(self):
        self.velocity_history.clear()
        self.current_intent = None
        self._baseline_collected = False
        self._baseline = 0.0