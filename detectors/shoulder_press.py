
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

        left_score = sum(
            (landmarks[idx].visibility or 0.0)
            for idx in [
                self.LEFT_SHOULDER,
                self.LEFT_ELBOW,
                self.LEFT_WRIST
            ]
        )

        right_score = sum(
            (landmarks[idx].visibility or 0.0)
            for idx in [
                self.RIGHT_SHOULDER,
                self.RIGHT_ELBOW,
                self.RIGHT_WRIST
            ]
        )

        if left_score >= right_score:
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
        # 2. Check upper-body visibility
        # --------------------------------

        arm_visible = (
            self.is_visible(landmarks, shoulder_idx)
            and self.is_visible(landmarks, elbow_idx)
            and self.is_visible(landmarks, wrist_idx)
        )

        if not arm_visible:
            return {
                "reps": self.reps,
                "elbow_angle": 0,
                "extension_status": "ARM NOT VISIBLE",
                "back_arch_status": "N/A"
            }

        # --------------------------------
        # 3. Calculate elbow angle
        # --------------------------------

        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx)
        )

        # --------------------------------
        # 4. Repetition detection
        # --------------------------------
        #
        # Starting position: elbow bent
        # Press upward: elbow extends
        # One rep is counted at full extension.
        #
        # The stage prevents multiple counts
        # while the arm remains extended.

        if self.stage is None:

            if elbow_angle <= self.DOWN_THRESHOLD:
                self.stage = "down"

            elif elbow_angle >= self.UP_THRESHOLD:
                self.stage = "up"

        elif (
            self.stage == "down"
            and elbow_angle >= self.UP_THRESHOLD
        ):
            self.reps += 1
            self.stage = "up"

        elif (
            self.stage == "up"
            and elbow_angle <= self.DOWN_THRESHOLD
        ):
            self.stage = "down"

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
        # 6. Back angle calculation
        # --------------------------------

        back_visible = (
            self.is_visible(landmarks, shoulder_idx)
            and self.is_visible(landmarks, hip_idx)
            and self.is_visible(landmarks, knee_idx)
        )

        if back_visible:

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

        else:
            back_arch_status = "N/A"

        # --------------------------------
        # 8. Return metrics
        # --------------------------------

        return {
            "reps": self.reps,
            "elbow_angle": int(elbow_angle),
            "extension_status": extension_status,
            "back_arch_status": back_arch_status
        }
