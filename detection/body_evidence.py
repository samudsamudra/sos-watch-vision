import math


def has_body_evidence(box, points, confidence=.45):
    if len(points) < 17:
        return False
    left, top, right, bottom = box
    if right <= left or bottom <= top:
        return False

    def visible(index):
        x, y, score = points[index]
        return score >= confidence and left <= x <= right and top <= y <= bottom

    minimum_span = max(4, .08 * max(right - left, bottom - top))
    for shoulder, hip, other_shoulder in ((5, 11, 6), (6, 12, 5)):
        if not visible(shoulder):
            continue
        shoulder_y = points[shoulder][1]
        head = any(visible(index) and shoulder_y - points[index][1] >= minimum_span for index in range(5))
        torso = visible(hip) and points[hip][1] - shoulder_y >= minimum_span
        shoulders = visible(other_shoulder) and math.dist(points[shoulder][:2], points[other_shoulder][:2]) >= minimum_span
        if (head and shoulders) or (torso and (head or shoulders)):
            return True
    return False
