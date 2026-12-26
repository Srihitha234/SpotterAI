
import os
import cv2
import time
import threading
import traceback
import av
import mediapipe as mp

from streamlit_webrtc import VideoProcessorBase
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from detectors.squat import SquatDetector
from detectors.pushup import PushUpDetector
from detectors.biceps_curl import BicepsCurlDetector
from detectors.shoulder_press import ShoulderPressDetector
from detectors.lunges import LungesDetector

from services.config.workout_config import POSE_CONNECTIONS


class VideoProcessorClass(VideoProcessorBase):

    def __init__(self):

        self._lock = threading.Lock()
        self._latest_metrics = None
        self._exercise_type = "Squats"
        self._frame_timestamps_ms = 0
        self._last_error = None

        # Debugging counters
        self._frame_count = 0
        self._last_frame_log_time = time.monotonic()

        print("1. Initializing VideoProcessor")

        # --------------------------------
        # 1. Load MediaPipe model
        # --------------------------------

        model_path = os.path.join(
            os.getcwd(),
            "ml_model",
            "pose_landmarker_full.task"
        )

        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Pose model not found: {model_path}"
            )

        print("2. Loading MediaPipe model")

        base_option = python.BaseOptions(
            model_asset_path=model_path
        )

        options = vision.PoseLandmarkerOptions(
            base_options=base_option,
            running_mode=vision.RunningMode.VIDEO,
            min_pose_detection_confidence=0.7,
            min_pose_presence_confidence=0.7,
            min_tracking_confidence=0.7,
            output_segmentation_masks=False
        )

        print("3. Creating PoseLandmarker")

        self._landmarker = (
            vision.PoseLandmarker.create_from_options(options)
        )

        print("4. MediaPipe model loaded successfully")

        # --------------------------------
        # 2. Initialize exercise detectors
        # --------------------------------

        self._detectors = {
            "Squats": SquatDetector(),
            "Push-ups": PushUpDetector(),
            "Bicep Curls (Dumbell)": BicepsCurlDetector(),
            "Shoulder Press": ShoulderPressDetector(),
            "Lunges": LungesDetector()
        }

        print("5. All exercise detectors initialized")

    # -----------------------------------
    # VISIBILITY CHECK
    # -----------------------------------

    def _is_visible(self, landmark):

        visibility = landmark.visibility

        return (
            visibility is not None
            and visibility >= 0.7
        )

    # -----------------------------------
    # METRICS MANAGEMENT
    # -----------------------------------

    def set_latest_metrics(self, metrics):

        with self._lock:
            self._latest_metrics = metrics.copy()

    def get_latest_metrics(self):

        with self._lock:

            if self._latest_metrics is None:
                return None

            return self._latest_metrics.copy()

    # -----------------------------------
    # EXERCISE MANAGEMENT
    # -----------------------------------

    def set_exercise(self, exercise_type):

        with self._lock:

            if exercise_type not in self._detectors:
                print(
                    f"WARNING: Unknown exercise: {exercise_type}"
                )
                return

            if exercise_type != self._exercise_type:

                print(
                    f"Switching exercise: "
                    f"{self._exercise_type} -> {exercise_type}"
                )

                self._exercise_type = exercise_type

                self._detectors[exercise_type].reset()

                self._latest_metrics = None

    def get_exercise(self):

        with self._lock:
            return self._exercise_type

    # -----------------------------------
    # SKELETON DRAWING
    # -----------------------------------

    def _draw_skeleton(self, img, landmarks):

        h, w = img.shape[:2]

        for start_idx, end_idx in POSE_CONNECTIONS:

            p1 = landmarks[start_idx]
            p2 = landmarks[end_idx]

            if (
                self._is_visible(p1)
                and self._is_visible(p2)
            ):

                cv2.line(
                    img,
                    (int(p1.x * w), int(p1.y * h)),
                    (int(p2.x * w), int(p2.y * h)),
                    (0, 255, 0),
                    3
                )

        for lm in landmarks:

            if self._is_visible(lm):

                cv2.circle(
                    img,
                    (int(lm.x * w), int(lm.y * h)),
                    5,
                    (255, 0, 0),
                    -1
                )

        return img

    # -----------------------------------
    # NO POSE WARNING
    # -----------------------------------

    def _draw_no_pose_warnings(self, img):

        cv2.putText(
            img,
            "NO POSE DETECTED",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2,
            cv2.LINE_AA
        )

        cv2.putText(
            img,
            "PLEASE FACE THE CAMERA",
            (30, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2,
            cv2.LINE_AA
        )

    # -----------------------------------
    # EXERCISE OVERLAYS
    # -----------------------------------

    def _draw_overlays(self, img, metrics, ex_type):

        if ex_type == "Squats":
            self._draw_squats_overlays(img, metrics)

        elif ex_type == "Push-ups":
            self._draw_pushup_overlays(img, metrics)

        elif ex_type == "Bicep Curls (Dumbell)":
            self._draw_curl_overlays(img, metrics)

        elif ex_type == "Shoulder Press":
            self._draw_press_overlays(img, metrics)

        elif ex_type == "Lunges":
            self._draw_lunge_overlays(img, metrics)

    def _draw_squats_overlays(self, img, metrics):

        h, _ = img.shape[:2]

        cv2.putText(
            img,
            f"DEPTH: {metrics['depth_status']}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

    def _draw_pushup_overlays(self, img, metrics):

        h, _ = img.shape[:2]

        cv2.putText(
            img,
            f"BODY: {metrics['body_alignment']} | "
            f"HIP: {metrics['hip_status']}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

    def _draw_curl_overlays(self, img, metrics):

        h, _ = img.shape[:2]

        cv2.putText(
            img,
            f"SWING: {metrics['swing_status']}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

    def _draw_press_overlays(self, img, metrics):

        h, _ = img.shape[:2]

        cv2.putText(
            img,
            f"EXT: {metrics['extension_status']} | "
            f"BACK: {metrics['back_arch_status']}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

    def _draw_lunge_overlays(self, img, metrics):

        h, _ = img.shape[:2]

        cv2.putText(
            img,
            f"BALANCE: {metrics['balance_status']}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

    # -----------------------------------
    # MAIN VIDEO PROCESSING
    # -----------------------------------

    def recv(self, frame):

        try:

            # --------------------------------
            # Debug: Confirm incoming frames
            # --------------------------------

            self._frame_count += 1

            current_time = time.monotonic()

            # Print once every 2 seconds instead of
            # printing every frame.
            if current_time - self._last_frame_log_time >= 2:

                print(
                    f"VIDEO FRAMES RECEIVED: "
                    f"{self._frame_count}"
                )

                self._last_frame_log_time = current_time

            # --------------------------------
            # Convert incoming frame
            # --------------------------------

            image = frame.to_ndarray(format="bgr24")

            if image is None or image.size == 0:
                print("WARNING: Empty video frame")
                return frame

            # Mirror camera
            image = cv2.flip(image, 1)

            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(
                image,
                cv2.COLOR_BGR2RGB
            )

            # Create MediaPipe image
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=rgb_image
            )

            # Generate strictly increasing timestamps
            self._frame_timestamps_ms = max(
                self._frame_timestamps_ms + 1,
                int(time.monotonic() * 1000)
            )

            # --------------------------------
            # Run MediaPipe pose detection
            # --------------------------------

            result = self._landmarker.detect_for_video(
                mp_image,
                self._frame_timestamps_ms
            )

            # --------------------------------
            # Process detected pose
            # --------------------------------

            if result.pose_landmarks:

                landmarks = result.pose_landmarks[0]

                self._draw_skeleton(
                    image,
                    landmarks
                )

                # Keep detector selection and processing
                # synchronized with exercise changes.
                with self._lock:

                    exercise_type = self._exercise_type

                    detector = self._detectors.get(
                        exercise_type
                    )

                    if detector:

                        metrics = detector.process(
                            landmarks
                        )

                        if metrics:

                            self._latest_metrics = metrics.copy()

                            self._draw_overlays(
                                image,
                                metrics,
                                exercise_type
                            )

            else:

                self._draw_no_pose_warnings(image)

            self._last_error = None

            # --------------------------------
            # Return processed frame
            # --------------------------------

            return av.VideoFrame.from_ndarray(
                image,
                format="bgr24"
            )

        except Exception as error:

            error_message = (
                f"{type(error).__name__}: {error}"
            )

            if error_message != self._last_error:

                print("\nVIDEO PROCESSING ERROR:")
                traceback.print_exc()

                self._last_error = error_message

            # Try to return the original frame so that
            # a processing error does not hide the camera.
            return av.VideoFrame.from_ndarray(
                frame.to_ndarray(format="bgr24"),
                format="bgr24"
            )

    # -----------------------------------
    # CLEANUP
    # -----------------------------------

    def __del__(self):

        try:

            if hasattr(self, "_landmarker"):

                self._landmarker.close()

                print(
                    "MediaPipe PoseLandmarker closed."
                )

        except Exception as error:

            print(
                f"Error closing MediaPipe: {error}"
            )
