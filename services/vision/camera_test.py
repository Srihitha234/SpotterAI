
import cv2
import av

from streamlit_webrtc import VideoProcessorBase


class CameraTestProcessor(VideoProcessorBase):

    def recv(self, frame):

        # Read camera frame
        image = frame.to_ndarray(format="bgr24")

        # Mirror camera
        image = cv2.flip(image, 1)

        # Display status
        cv2.putText(
            image,
            "CAMERA WORKING",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )

        return av.VideoFrame.from_ndarray(
            image,
            format="bgr24"
        )
