
from core.base_exercise import BaseExercise


class LungesDetector(BaseExercise):

    DOWN_THRESHOLD = 100
    UP_THRESHOLD = 160

    BALANCE_TOLERANCE = 0.10

    def __init__(self):
        super().__init__()

    def reset(self):
        self.reps = 0
        self.stage = None

    def process(self, landmarks):

        # --------------------------------
        # 1. Calculate both knee angles
        # --------------------------------

        left_knee_angle = self.calculate_angle(
            self.get_point(landmarks, self.LEFT_HIP),
            self.get_point(landmarks, self.LEFT_KNEE),
            self.get_point(landmarks, self.LEFT_ANKLE)
        )

        right_knee_angle = self.calculate_angle(
            self.get_point(landmarks, self.RIGHT_HIP),
            self.get_point(landmarks, self.RIGHT_KNEE),
            self.get_point(landmarks, self.RIGHT_ANKLE)
        )

        # --------------------------------
        # 2. Identify the front leg
        # --------------------------------

        if left_knee_angle <= right_knee_angle:

            front_knee_angle = left_knee_angle

            front_hip_idx = self.LEFT_HIP
            front_knee_idx = self.LEFT_KNEE
            front_ankle_idx = self.LEFT_ANKLE

            shoulder_idx_for_torso = self.LEFT_SHOULDER

        else:

            front_knee_angle = right_knee_angle

            front_hip_idx = self.RIGHT_HIP
            front_knee_idx = self.RIGHT_KNEE
            front_ankle_idx = self.RIGHT_ANKLE

            shoulder_idx_for_torso = self.RIGHT_SHOULDER

        # --------------------------------
        # 3. Check landmark visibility
        # --------------------------------

        key_landmarks_visible = (
            self.is_visible(landmarks, front_hip_idx)
            and self.is_visible(landmarks, front_knee_idx)
            and self.is_visible(landmarks, front_ankle_idx)
            and self.is_visible(landmarks, shoulder_idx_for_torso)
        )

        # --------------------------------
        # 4. Lunge repetition detection
        # --------------------------------

        if key_landmarks_visible:

            if front_knee_angle < self.DOWN_THRESHOLD:
                self.stage = "down"

            elif (
                front_knee_angle > self.UP_THRESHOLD
                and self.stage == "down"
            ):
                self.stage = "up"
                self.reps += 1

        # --------------------------------
        # 5. Calculate torso angle
        # --------------------------------

        torso_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx_for_torso),
            self.get_point(landmarks, front_hip_idx),
            self.get_point(landmarks, front_knee_idx)
        )

        # --------------------------------
        # 6. Calculate lateral balance
        # --------------------------------

        shoulder_mid_x = (
            landmarks[self.LEFT_SHOULDER].x
            + landmarks[self.RIGHT_SHOULDER].x
        ) / 2

        hip_mid_x = (
            landmarks[self.LEFT_HIP].x
            + landmarks[self.RIGHT_HIP].x
        ) / 2

        lateral_offset = abs(shoulder_mid_x - hip_mid_x)

        if lateral_offset <= self.BALANCE_TOLERANCE:
            balance_status = "BALANCED"

        else:
            balance_status = "OFF BALANCE"

        # --------------------------------
        # 7. Return metrics
        # --------------------------------

        return {
            "reps": self.reps,
            "front_knee_angle": int(front_knee_angle),
            "torso_angle": int(torso_angle),
            "balance_status": balance_status
        }
