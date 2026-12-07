import math
import time
from collections import defaultdict, deque


class HandSignRecognizer:
    """Experimental per-person multi-level verifier for CLOSED -> OPEN -> CLOSED."""

    FINGER_PAIRS = [(8, 6), (12, 10), (16, 14), (20, 18)]

    def __init__(
        self, extended_ratio=1.18, open_fingers_required=4,
        closed_fingers_max=1, stable_frames=3,
        observation_cycles=1, candidate_cycles=2,
        confirmed_cycles=3, alert_cycles=5,
        observation_window_seconds=6.0, candidate_window_seconds=8.0,
        confirmation_window_seconds=10.0, alert_cooldown_seconds=60.0,
        state_timeout_seconds=12.0,
    ):
        self.extended_ratio = extended_ratio
        self.open_fingers_required = open_fingers_required
        self.closed_fingers_max = closed_fingers_max
        self.stable_frames = stable_frames
        self.observation_cycles = observation_cycles
        self.candidate_cycles = candidate_cycles
        self.confirmed_cycles = confirmed_cycles
        self.alert_cycles = alert_cycles
        self.observation_window_seconds = observation_window_seconds
        self.candidate_window_seconds = candidate_window_seconds
        self.confirmation_window_seconds = confirmation_window_seconds
        self.alert_cooldown_seconds = alert_cooldown_seconds
        self.state_timeout_seconds = state_timeout_seconds
        self.states = defaultdict(self._new_state)

    @staticmethod
    def _new_state():
        return {
            "candidate_pose": "UNKNOWN", "candidate_frames": 0,
            "stable_pose": "UNKNOWN", "sequence": "WAIT_CLOSED",
            "cycle_times": deque(), "level": 0,
            "last_seen": time.monotonic(), "last_alert_time": 0.0,
        }

    @staticmethod
    def _distance(a, b):
        return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))

    def classify_pose(self, landmarks):
        wrist = landmarks[0]
        extended = 0
        for tip_idx, pip_idx in self.FINGER_PAIRS:
            if self._distance(wrist, landmarks[tip_idx]) > (
                self._distance(wrist, landmarks[pip_idx]) * self.extended_ratio
            ):
                extended += 1
        if extended >= self.open_fingers_required:
            pose = "OPEN"
        elif extended <= self.closed_fingers_max:
            pose = "CLOSED"
        else:
            pose = "PARTIAL"
        return pose, extended

    def update(self, hands, now=None):
        now = time.monotonic() if now is None else now
        output = []
        for index, hand in enumerate(hands):
            person_id = hand.get("person_id")
            label = hand.get("label", "Unknown")
            identity = (
                f"PERSON_{person_id}_{label}"
                if person_id is not None else f"UNASSIGNED_{label}_{index}"
            )
            state = self.states[identity]
            state["last_seen"] = now

            pose, extended = self.classify_pose(hand["normalized_landmarks"])
            if pose == state["candidate_pose"]:
                state["candidate_frames"] += 1
            else:
                state["candidate_pose"] = pose
                state["candidate_frames"] = 1

            if state["candidate_frames"] >= self.stable_frames:
                stable = state["candidate_pose"]
                if stable != state["stable_pose"]:
                    state["stable_pose"] = stable
                    self._advance_sequence(state, stable, now)

            self._expire_cycles(state, now)
            self._update_level(state, now)

            cooldown_ready = now - state["last_alert_time"] >= self.alert_cooldown_seconds
            new_alert = state["level"] >= 4 and cooldown_ready
            if new_alert:
                state["last_alert_time"] = now

            output.append({
                "identity": identity, "person_id": person_id, "label": label,
                "pose": state["stable_pose"], "extended_fingers": extended,
                "cycles": len(state["cycle_times"]), "level": state["level"],
                "level_name": self.level_name(state["level"]),
                "candidate": state["level"] >= 2,
                "confirmed": state["level"] >= 3,
                "alert": state["level"] >= 4, "new_alert": new_alert,
            })

        stale = [
            key for key, state in self.states.items()
            if now - state["last_seen"] > self.state_timeout_seconds
        ]
        for key in stale:
            del self.states[key]
        return output

    def _advance_sequence(self, state, pose, now):
        if pose == "CLOSED":
            if state["sequence"] == "WAIT_CLOSED":
                state["sequence"] = "WAIT_OPEN"
            elif state["sequence"] == "WAIT_CLOSE_AFTER_OPEN":
                state["cycle_times"].append(now)
                state["sequence"] = "WAIT_OPEN"
        elif pose == "OPEN" and state["sequence"] == "WAIT_OPEN":
            state["sequence"] = "WAIT_CLOSE_AFTER_OPEN"

    def _expire_cycles(self, state, now):
        window = max(
            self.observation_window_seconds,
            self.candidate_window_seconds,
            self.confirmation_window_seconds,
        )
        while state["cycle_times"] and now - state["cycle_times"][0] > window:
            state["cycle_times"].popleft()

    def _update_level(self, state, now):
        times = state["cycle_times"]
        count = len(times)
        if count == 0:
            state["level"] = 0
            return
        span = now - times[0]
        if count >= self.alert_cycles and span <= self.confirmation_window_seconds:
            state["level"] = 4
        elif count >= self.confirmed_cycles and span <= self.confirmation_window_seconds:
            state["level"] = 3
        elif count >= self.candidate_cycles and span <= self.candidate_window_seconds:
            state["level"] = 2
        elif count >= self.observation_cycles and span <= self.observation_window_seconds:
            state["level"] = 1
        else:
            state["level"] = 0

    @staticmethod
    def level_name(level):
        return {
            0: "NORMAL", 1: "OBSERVATION", 2: "SOS CANDIDATE",
            3: "CONFIRMED PATTERN", 4: "SOS ALERT",
        }.get(level, "UNKNOWN")

    def reset(self):
        self.states.clear()
