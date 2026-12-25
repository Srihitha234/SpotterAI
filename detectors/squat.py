
from core.base_exercise import BaseExercise


class SquatDetector(BaseExercise):
    DOWN_THRESHOLD = 90
    UP_THRESHOLD = 160
    def __init__(self):
        super().__init__()

    def reset(self):
        self.reps = 0
        self.stage = None

    def process(self, landmarks):

        # Calculate left knee angle
        left_knee_angle = self.calculate_angle(
            self.get_point(landmarks, self.LEFT_HIP),
            self.get_point(landmarks, self.LEFT_KNEE),
            self.get_point(landmarks, self.LEFT_ANKLE)
        )

        # Calculate right knee angle
        right_knee_angle = self.calculate_angle(
            self.get_point(landmarks, self.RIGHT_HIP),
            self.get_point(landmarks, self.RIGHT_KNEE),
            self.get_point(landmarks, self.RIGHT_ANKLE)
        )

        # Check knee visibility safely
        left_vis = landmarks[self.LEFT_KNEE].visibility or 0.0
        right_vis = landmarks[self.RIGHT_KNEE].visibility or 0.0

        # Select the more visible leg
        if left_vis >= right_vis:

            knee_angle = left_knee_angle

            hip_idx = self.LEFT_HIP
            knee_idx = self.LEFT_KNEE
            ankle_idx = self.LEFT_ANKLE
            shoulder_idx = self.LEFT_SHOULDER

        else:

            knee_angle = right_knee_angle

            hip_idx = self.RIGHT_HIP
            knee_idx = self.RIGHT_KNEE
            ankle_idx = self.RIGHT_ANKLE
            shoulder_idx = self.RIGHT_SHOULDER

        # Calculate back angle
        back_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, hip_idx),
            self.get_point(landmarks, knee_idx)
        )

        # Check visibility of important landmarks
        key_landmark_visible = (
            self.is_visible(landmarks, hip_idx)
            and self.is_visible(landmarks, knee_idx)
            and self.is_visible(landmarks, ankle_idx)
            and self.is_visible(landmarks, shoulder_idx)
        )

        # Squat repetition detection
        if key_landmark_visible:

            if knee_angle < self.DOWN_THRESHOLD:
                self.stage = "down"

            if knee_angle >= self.UP_THRESHOLD and self.stage == "down":
                self.stage = "up"
                self.reps += 1

        # Determine squat depth status
        if self.stage == "down":

            depth_status = (
                "GOOD DEPTH"
                if knee_angle <= self.DOWN_THRESHOLD
                else "TOO HIGH"
            )

        elif self.stage == "up":

            depth_status = "STANDING"

        else:

            depth_status = "N/A"

        # Return metrics
        return {
            "reps": self.reps,
            "knee_angle": int(knee_angle),
            "back_angle": int(back_angle),
            "depth_status": depth_status
        }
