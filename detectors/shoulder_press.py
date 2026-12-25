
from core.base_exercise import BaseExercise


class ShoulderPressDetector(BaseExercise):

    UP_THRESHOLD = 160
    DOWN_THRESHOLD = 90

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
            knee_idx = self.LEFT_KNEE

        else:

            shoulder_idx = self.RIGHT_SHOULDER
            elbow_idx = self.RIGHT_ELBOW
            wrist_idx = self.RIGHT_WRIST
            hip_idx = self.RIGHT_HIP
            knee_idx = self.RIGHT_KNEE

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
            and self.is_visible(landmarks, hip_idx)
            and self.is_visible(landmarks, knee_idx)
        )

        # --------------------------------
        # 4. Repetition detection
        # --------------------------------

        if key_landmarks_visible:

            if elbow_angle > self.UP_THRESHOLD:
                self.stage = "up"

            elif (
                elbow_angle < self.DOWN_THRESHOLD
                and self.stage == "up"
            ):
                self.stage = "down"
                self.reps += 1

        # --------------------------------
        # 5. Arm extension status
        # --------------------------------

        if elbow_angle >= self.UP_THRESHOLD:
            extension_status = "FULL EXTENSION"

        elif elbow_angle >= 130:
            extension_status = "NEARLY EXTENDED"

        elif elbow_angle >= self.DOWN_THRESHOLD:
            extension_status = "PRESSING"

        else:
            extension_status = "START POSITION"

        # --------------------------------
        # 6. Calculate back angle
        # --------------------------------

        back_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, hip_idx),
            self.get_point(landmarks, knee_idx)
        )

        # --------------------------------
        # 7. Back arch detection
        # --------------------------------

        if back_angle >= 160:
            back_arch_status = "Neutral"

        elif back_angle >= 140:
            back_arch_status = "Slight Arch"

        else:
            back_arch_status = "Excessive Arch"

        # --------------------------------
        # 8. Return metrics
        # --------------------------------

        return {
            "reps": self.reps,
            "elbow_angle": int(elbow_angle),
            "extension_status": extension_status,
            "back_arch_status": back_arch_status
        }
