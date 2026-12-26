
import streamlit as st
import cv2
import av

from streamlit_webrtc import (
    webrtc_streamer,
    WebRtcMode,
    VideoProcessorBase
)


class CameraTestProcessor(VideoProcessorBase):

    def recv(self, frame):

        image = frame.to_ndarray(format="bgr24")
        image = cv2.flip(image, 1)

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


st.set_page_config(page_title="SpotterAI Camera Test")

st.title("Camera Connection Test")

ctx = webrtc_streamer(
    key="camera-test",
    mode=WebRtcMode.SENDRECV,
    video_processor_factory=CameraTestProcessor,
    rtc_configuration={
        "iceServers": [
            {"urls": ["stun:stun.l.google.com:19302"]}
        ]
    },
    media_stream_constraints={
        "video": True,
        "audio": False
    },
    async_processing=False
)

if ctx.state.playing:
    st.success("Camera connection active!")
else:
    st.info("Click Start to activate your camera.")
