
from core.base_exercise import BaseExercise


class PushUpDetector(BaseExercise):

    DOWN_THRESHOLD = 90
    UP_THRESHOLD = 160

    HIP_SAG_TOLERANCE = 0.08

    def __init__(self):
        super().__init__()

    def reset(self):
        self.reps = 0
        self.stage = None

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
            hip_idx = self.LEFT_HIP
            ankle_idx = self.LEFT_ANKLE

        else:

            shoulder_idx = self.RIGHT_SHOULDER
            elbow_idx = self.RIGHT_ELBOW
            wrist_idx = self.RIGHT_WRIST
            hip_idx = self.RIGHT_HIP
            ankle_idx = self.RIGHT_ANKLE

        # --------------------------------
        # 2. Calculate angles
        # --------------------------------

        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx)
        )

        body_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, hip_idx),
            self.get_point(landmarks, ankle_idx)
        )

        # --------------------------------
        # 3. Calculate hip deviation
        # --------------------------------

        shoulder_y = landmarks[shoulder_idx].y
        ankle_y = landmarks[ankle_idx].y
        hip_y = landmarks[hip_idx].y

        expected_hip_y = (shoulder_y + ankle_y) / 2

        hip_deviation = hip_y - expected_hip_y

        # --------------------------------
        # 4. Check landmark visibility
        # --------------------------------

        key_landmarks_visible = (
            self.is_visible(landmarks, shoulder_idx)
            and self.is_visible(landmarks, elbow_idx)
            and self.is_visible(landmarks, wrist_idx)
            and self.is_visible(landmarks, hip_idx)
            and self.is_visible(landmarks, ankle_idx)
        )

        # --------------------------------
        # 5. Push-up repetition detection
        # --------------------------------

        if key_landmarks_visible:

            if elbow_angle < self.DOWN_THRESHOLD:
                self.stage = "down"

            elif (
                elbow_angle > self.UP_THRESHOLD
                and self.stage == "down"
            ):
                self.stage = "up"
                self.reps += 1

        # --------------------------------
        # 6. Body alignment detection
        # --------------------------------

        if body_angle > 160:
            body_alignment = "Straight"

        elif body_angle > 140:
            body_alignment = "Slight Bend"

        else:
            body_alignment = "Poor Form"

        # --------------------------------
        # 7. Hip position detection
        # --------------------------------

        if abs(hip_deviation) <= self.HIP_SAG_TOLERANCE:

            hip_status = "LEVEL"

        elif hip_deviation > self.HIP_SAG_TOLERANCE:

            hip_status = "SAGGING"

        else:

            hip_status = "PIKED UP"

        # --------------------------------
        # 8. Return metrics
        # --------------------------------

        return {
            "reps": self.reps,
            "elbow_angle": int(elbow_angle),
            "body_alignment": body_alignment,
            "hip_status": hip_status
        }
