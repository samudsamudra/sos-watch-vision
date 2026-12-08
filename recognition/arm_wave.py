import math
import time

from recognition.hand_sign_recognizer import HandSignRecognizer


class ArmWaveRecognizer(HandSignRecognizer):
    JOINT_GRACE_SECONDS = .35
    TURN_TIMEOUT_SECONDS = 2.5

    def update(self, people, now=None):
        now = time.monotonic() if now is None else now
        output = []
        for person in people:
            track_id = person["track_id"]
            points = person["keypoints"]
            if track_id is None or len(points) < 17:
                continue
            gestures = []
            raised = False
            for shoulder, elbow, wrist in ((5, 7, 9), (6, 8, 10)):
                state = self.states[(track_id, wrist)]
                previous = state.get("valid_time")
                state["last_seen"] = now
                state["sample_time"] = now
                shoulder_point, elbow_point, wrist_point = points[shoulder], points[elbow], points[wrist]
                if min(shoulder_point[2], elbow_point[2], wrist_point[2]) < .55:
                    if "anchor" in state and previous is not None and now - previous <= self.JOINT_GRACE_SECONDS:
                        self._expire_cycles(state, now)
                        self._update_level(state, now)
                        gestures.append((state, False))
                        raised = True
                    else:
                        state.pop("anchor", None)
                    continue
                length = math.dist(shoulder_point[:2], elbow_point[:2]) + math.dist(elbow_point[:2], wrist_point[:2])
                if length <= 0 or wrist_point[1] >= shoulder_point[1] - .05 * length:
                    state.pop("anchor", None)
                    continue
                raised = True
                state["valid_time"] = now
                position = (wrist_point[0] - shoulder_point[0]) / length
                if "anchor" not in state or previous is None or now - previous > self.JOINT_GRACE_SECONDS or now - state["turn_time"] > self.TURN_TIMEOUT_SECONDS:
                    state.update(anchor=position, direction=0, turns=0, turn_time=now)
                delta = position - state["anchor"]
                if abs(delta) >= .18:
                    direction = 1 if delta > 0 else -1
                    if direction != state["direction"]:
                        if state["direction"]:
                            state["turns"] += 1
                            if state["turns"] == 2:
                                state["cycle_times"].append(now)
                                state["turns"] = 0
                        state["direction"] = direction
                        state["turn_time"] = now
                    state["anchor"] = position
                self._expire_cycles(state, now)
                self._update_level(state, now)
                gestures.append((state, True))
            if raised:
                best, fresh = max(gestures, key=lambda item: (item[0]["level"], item[1]))
                level = max(1, best["level"])
                new_alert = fresh and level == 4 and now - best.get("last_wave_alert", -math.inf) >= self.alert_cooldown_seconds
                if new_alert:
                    for state, _ in gestures:
                        state["last_wave_alert"] = now
                output.append(dict(person_id=track_id, level=level, level_name="LENGAN TERANGKAT" if level == 1 else self.level_name(level),
                                   cycles=len(best["cycle_times"]), candidate=level >= 2,
                                   confirmed=level >= 3, new_alert=new_alert))
        for key, state in list(self.states.items()):
            if state.get("sample_time") is not None and now - state["sample_time"] > self.state_timeout_seconds:
                del self.states[key]
        return output
