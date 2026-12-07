import math
import time

from recognition.hand_sign_recognizer import HandSignRecognizer


class HTSRecognizer(HandSignRecognizer):
    def classify_pose(self, landmarks):
        fingers = [(base, base + 1, base + 3) for base in (5, 9, 13, 17)]
        required = {index for finger in fingers for index in finger}
        if len(landmarks) != 21 or any(landmarks[index][2] < .45 for index in required):
            return "PARTIAL", 0
        extended = 0
        folded = 0
        for base, middle, tip in fingers:
            start, joint, end = (landmarks[index][:2] for index in (base, middle, tip))
            length = math.dist(start, joint) + math.dist(joint, end)
            if length <= 0:
                return "PARTIAL", 0
            straightness = math.dist(start, end) / length
            extended += straightness >= .91 and math.dist(start, end) >= 1.6 * math.dist(start, joint)
            folded += straightness <= .80
        return ("OPEN" if extended == 4 else "CLOSED" if folded == 4 else "PARTIAL"), extended

    def update(self, hands, now=None):
        now = time.monotonic() if now is None else now
        for state in self.states.values():
            if now - state["last_seen"] > self.state_timeout_seconds:
                continue
            if now - state["last_seen"] > .55:
                state.update(candidate_pose="UNKNOWN", candidate_frames=0,
                             stable_pose="UNKNOWN", sequence="WAIT_CLOSED")
        return super().update(hands, now)

    def _advance_sequence(self, state, pose, now):
        translated = {"OPEN": "CLOSED", "CLOSED": "OPEN"}.get(pose, pose)
        super()._advance_sequence(state, translated, now)
