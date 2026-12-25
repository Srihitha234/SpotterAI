
import math
from core.base_exercise import BaseExercise


class BicepsCurlDetector(BaseExercise):

    UP_THRESHOLD = 50
    DOWN_THRESHOLD = 160

    ELBOW_DRIFT_TOLERANCE = 0.06
    SWING_THRESHOLD = 15

    def __init__(self):
        super().__init__()
        self._shoulder_x_baseline = None

    def reset(self):
        self.reps = 0
        self.stage = None
        self._shoulder_x_baseline = None

    def process(self, landmarks):

        # --------------------------------
        # 1. Select the more visible arm
        # --------------------------------

        left_vis = landmarks[self.LEFT_ELBOW].visibility or 0.0
        right_vis = landmarks[self.RIGHT_ELBOW].visibility or 0.0

        if left_vis >= right_vis:

            shoulder_idx = self.LEFT_SHOULDER
            elbow_idx = self.LEFT_ELBOW
            wrist_idx = self.LEFT_WRIST

        else:

            shoulder_idx = self.RIGHT_SHOULDER
            elbow_idx = self.RIGHT_ELBOW
            wrist_idx = self.RIGHT_WRIST

        # --------------------------------
        # 2. Calculate elbow angle
        # --------------------------------

        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx)
        )

        # --------------------------------
        # 3. Check landmark visibility
        # --------------------------------

        key_landmarks_visible = (
            self.is_visible(landmarks, shoulder_idx)
            and self.is_visible(landmarks, elbow_idx)
            and self.is_visible(landmarks, wrist_idx)
        )

        # --------------------------------
        # 4. Biceps curl repetition detection
        # --------------------------------

        if key_landmarks_visible:

            if elbow_angle < self.UP_THRESHOLD:
                self.stage = "up"

            elif (
                elbow_angle > self.DOWN_THRESHOLD
                and self.stage == "up"
            ):
                self.stage = "down"
                self.reps += 1

        # --------------------------------
        # 5. Elbow drift detection
        # --------------------------------

        shoulder_x = landmarks[shoulder_idx].x
        elbow_x = landmarks[elbow_idx].x

        elbow_drift = abs(elbow_x - shoulder_x)

        if elbow_drift <= self.ELBOW_DRIFT_TOLERANCE:
            shoulder_status = "STABLE"
        else:
            shoulder_status = "ELBOW DRIFTING"

        # --------------------------------
        # 6. Calculate torso movement
        # --------------------------------

        shoulder_mid_x = (
            landmarks[self.LEFT_SHOULDER].x
            + landmarks[self.RIGHT_SHOULDER].x
        ) / 2

        shoulder_mid_y = (
            landmarks[self.LEFT_SHOULDER].y
            + landmarks[self.RIGHT_SHOULDER].y
        ) / 2

        hip_mid_x = (
            landmarks[self.LEFT_HIP].x
            + landmarks[self.RIGHT_HIP].x
        ) / 2

        hip_mid_y = (
            landmarks[self.LEFT_HIP].y
            + landmarks[self.RIGHT_HIP].y
        ) / 2

        dx = shoulder_mid_x - hip_mid_x
        dy = shoulder_mid_y - hip_mid_y

        torso_angle_from_vertical = self._safe_angle(dx, dy)

        # --------------------------------
        # 7. Swing detection
        # --------------------------------

        if torso_angle_from_vertical <= self.SWING_THRESHOLD:
            swing_status = "NO SWING"
        else:
            swing_status = "SWINGING"

        # --------------------------------
        # 8. Return metrics
        # --------------------------------

        return {
            "reps": self.reps,
            "elbow_angle": int(elbow_angle),
            "shoulder_status": shoulder_status,
            "swing_status": swing_status
        }

    def _safe_angle(self, dx, dy):

        if dy == 0:
            return 90.0

        return math.degrees(
            math.atan2(abs(dx), abs(dy))
        )
