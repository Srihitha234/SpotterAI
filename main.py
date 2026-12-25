
import streamlit as st
import time
import os

from services.auth.login_wall import render_login_wall
from services.state.session_defaults import initial_session_defaults
from services.config.workout_config import EXERCISE_OPTIONS
from services.ui.style_loader import (
    load_css,
    inject_local_font,
    inject_webrtc_styles
)
from services.persistance.exercise_repository import init_db
from streamlit_webrtc import webrtc_streamer, WebRtcMode
from services.vision.exercise_video_processor import VideoProcessorClass
from services.tracking.metrics import sync_metrics_update


# ==========================================
# 1. RESET EXERCISE METRICS
# ==========================================

def reset_exercise_metrics():

    defaults = {
        "knee_angle": 0,
        "back_angle": 0,
        "elbow_angle": 0,
        "front_knee_angle": 0,
        "torso_angle": 0,

        "depth_status": "N/A",
        "body_alignment": "N/A",
        "hip_status": "N/A",
        "shoulder_status": "N/A",
        "swing_status": "N/A",
        "extension_status": "N/A",
        "back_arch_status": "N/A",
        "balance_status": "N/A",
    }

    for key, value in defaults.items():
        st.session_state[key] = value


# ==========================================
# 2. START WORKOUT CALLBACK
# ==========================================

def start_workout():

    # Get the selected exercise from the dropdown
    selected_exercise = st.session_state["plan_exercise"]

    # Save active exercise
    st.session_state["exercise_type"] = selected_exercise
    st.session_state["last_exercise_type"] = selected_exercise

    # Save workout targets
    st.session_state["target_sets"] = int(
        st.session_state["plan_sets"]
    )

    st.session_state["reps_per_set"] = int(
        st.session_state["plan_reps"]
    )

    # Reset progress
    st.session_state["reps"] = 0
    st.session_state["current_set_reps"] = 0
    st.session_state["sets_completed"] = 0

    st.session_state["workout_complete"] = False

    st.session_state["last_notified_sets_completed"] = 0
    st.session_state["last_notified_workout_complete"] = False
    st.session_state["last_saved_sets_completed"] = 0

    st.session_state["set_cycle_started_at"] = 0.0

    # Reset previous exercise metrics
    reset_exercise_metrics()

    # Activate workout
    st.session_state["workout_started"] = True


# ==========================================
# 3. MAIN APPLICATION
# ==========================================

def main():

    # --------------------------------------
    # Page configuration
    # --------------------------------------

    st.set_page_config(
        page_icon="💪",
        page_title="AI Real-time GYM Trainer",
        initial_sidebar_state="expanded",
        layout="centered"
    )

    # --------------------------------------
    # Load CSS and initialize database
    # --------------------------------------

    load_css(
        os.path.join(
            os.getcwd(),
            "static",
            "style.css"
        )
    )

    inject_local_font(
        os.path.join(
            os.getcwd(),
            "static",
            "AdobeClean.otf"
        ),
        "AdobeClean"
    )

    init_db()

    # --------------------------------------
    # Authentication
    # --------------------------------------

    if not render_login_wall():
        return

    # --------------------------------------
    # Initialize session state
    # --------------------------------------

    initial_session_defaults()

    workout_started = st.session_state.get(
        "workout_started",
        False
    )

    # ======================================
    # 4. SIDEBAR
    # ======================================

    with st.sidebar:

        st.title("🏋️ Virtual Trainer")

        if st.session_state.get("username"):
            st.caption(
                f"🙍 Login as {st.session_state.username}"
            )

        st.divider()

        st.subheader("Workout Plan")

        # ----------------------------------
        # Before workout starts
        # ----------------------------------

        if not workout_started:

            st.selectbox(
                "Exercise",
                options=EXERCISE_OPTIONS,
                key="plan_exercise"
            )

            st.number_input(
                "Sets",
                min_value=0,
                max_value=50,
                key="plan_sets",
                step=1
            )

            st.number_input(
                "Reps per Set",
                min_value=0,
                max_value=50,
                key="plan_reps",
                step=1
            )

            st.markdown("")

            st.button(
                "Start Session",
                width="stretch",
                key="start_session_button",
                on_click=start_workout
            )

        # ----------------------------------
        # After workout starts
        # ----------------------------------

        else:

            exercise = st.session_state.get(
                "exercise_type",
                "Squats"
            )

            sets = st.session_state.get(
                "target_sets",
                0
            )

            reps = st.session_state.get(
                "reps_per_set",
                0
            )

            st.info(
                f"**{exercise}** -- {sets} Sets / {reps} Reps"
            )

            if st.button(
                "End Session",
                key="end_session_button",
                width="stretch"
            ):

                st.session_state["workout_started"] = False

                st.rerun()

        # ==================================
        # 5. WORKOUT PROGRESS
        # ==================================

        if workout_started:

            st.divider()

            exercise = st.session_state.get(
                "exercise_type"
            )

            total_reps = st.session_state.get(
                "reps",
                0
            )

            current_set_reps = st.session_state.get(
                "current_set_reps",
                0
            )

            reps_per_set = st.session_state.get(
                "reps_per_set",
                0
            )

            sets_completed = st.session_state.get(
                "sets_completed",
                0
            )

            target_sets = st.session_state.get(
                "target_sets",
                0
            )

            st.subheader("Progress")

            st.metric(
                "Total Reps",
                total_reps
            )

            st.metric(
                "Current Set Reps",
                f"{current_set_reps}/{reps_per_set}"
            )

            st.metric(
                "Sets Completed",
                f"{sets_completed}/{target_sets}"
            )

            st.divider()

            # ==================================
            # 6. EXERCISE-SPECIFIC METRICS
            # ==================================

            if exercise == "Squats":

                st.subheader("Squat Metrics")

                st.metric(
                    "Knee Angle",
                    f"{st.session_state.get('knee_angle', 0)}°"
                )

                st.metric(
                    "Back Angle",
                    f"{st.session_state.get('back_angle', 0)}°"
                )

                st.metric(
                    "Depth Status",
                    st.session_state.get(
                        "depth_status",
                        "N/A"
                    )
                )

            elif exercise == "Push-ups":

                st.subheader("Push-up Metrics")

                st.metric(
                    "Elbow Angle",
                    f"{st.session_state.get('elbow_angle', 0)}°"
                )

                st.metric(
                    "Body Alignment",
                    st.session_state.get(
                        "body_alignment",
                        "N/A"
                    )
                )

                st.metric(
                    "Hip Position",
                    st.session_state.get(
                        "hip_status",
                        "N/A"
                    )
                )

            elif exercise == "Bicep Curls (Dumbell)":

                st.subheader("Curl Metrics")

                st.metric(
                    "Elbow Angle",
                    f"{st.session_state.get('elbow_angle', 0)}°"
                )

                st.metric(
                    "Shoulder Stability",
                    st.session_state.get(
                        "shoulder_status",
                        "N/A"
                    )
                )

                st.metric(
                    "Swing Detection",
                    st.session_state.get(
                        "swing_status",
                        "N/A"
                    )
                )

            elif exercise == "Shoulder Press":

                st.subheader("Shoulder Press Metrics")

                st.metric(
                    "Elbow Angle",
                    f"{st.session_state.get('elbow_angle', 0)}°"
                )

                st.metric(
                    "Arm Extension",
                    st.session_state.get(
                        "extension_status",
                        "N/A"
                    )
                )

                st.metric(
                    "Back Arch",
                    st.session_state.get(
                        "back_arch_status",
                        "N/A"
                    )
                )

            elif exercise == "Lunges":

                st.subheader("Lunge Metrics")

                st.metric(
                    "Front Knee Angle",
                    f"{st.session_state.get('front_knee_angle', 0)}°"
                )

                st.metric(
                    "Torso Angle",
                    f"{st.session_state.get('torso_angle', 0)}°"
                )

                st.metric(
                    "Balance Status",
                    st.session_state.get(
                        "balance_status",
                        "N/A"
                    )
                )

    # ======================================
    # 7. MAIN APPLICATION AREA
    # ======================================

    st.title("AI Real Time Gym Coach")

    st.markdown(
        "#### Real-time pose detection with proactive AI voice coaching"
    )

    # --------------------------------------
    # Before workout starts
    # --------------------------------------

    if not workout_started:

        st.html("""
        <div style="
            border: 10px dashed #444;
            border-radius: 0px;
            padding: 48px 32px;
            text-align: center;
            color: #888;
            margin-top: 32px;
            margin-bottom: 32px;
        ">
            <h2 style="
                color: #ccc;
                margin-bottom: 16px;
            ">
                👈 Set your workout plan
            </h2>

            <p style="
                font-size: 1.05rem;
                line-height: 1.8;
            ">
                Choose your exercise, sets and reps in the sidebar,
                <br>
                then click <strong>Start Session</strong>
                to activate the camera and AI coach.
            </p>
        </div>
        """)

    # --------------------------------------
    # After workout starts
    # --------------------------------------

    else:

        selected_exercise = st.session_state.get(
            "exercise_type"
        )

        # ----------------------------------
        # Camera initialization
        # ----------------------------------

        context = webrtc_streamer(
            key="exercise-analysis",
            mode=WebRtcMode.SENDRECV,
            video_processor_factory=VideoProcessorClass,

            rtc_configuration={
                "iceServers": [
                    {
                        "urls": [
                            "stun:stun.l.google.com:19302"
                        ]
                    }
                ]
            },

            media_stream_constraints={
                "video": True,
                "audio": False
            },

            async_processing=True
        )

        # ----------------------------------
        # Synchronize selected exercise
        # ----------------------------------

        if context.video_processor and selected_exercise:

            context.video_processor.set_exercise(
                selected_exercise
            )

            processor_exercise = (
                context.video_processor.get_exercise()
            )

            # Temporary debugging information
            st.caption(
                f"Selected exercise: {selected_exercise} | "
                f"Processor exercise: {processor_exercise}"
            )

        # ----------------------------------
        # Update live metrics
        # ----------------------------------

        sync_metrics_update(context)

        # ----------------------------------
        # Refresh live workout display
        # ----------------------------------

        if context.state.playing:

            time.sleep(0.25)

            st.rerun()

    # ======================================
    # 8. WORKOUT HISTORY
    # ======================================

    st.markdown("#### Workout History")

    inject_webrtc_styles()


# ==========================================
# 9. RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    main()
