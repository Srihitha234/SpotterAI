
import streamlit as st
import os
import time
import pandas as pd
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
from services.persistance.exercise_repository import get_users_exercises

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

    selected_exercise = st.session_state["plan_exercise"]

    st.session_state["exercise_type"] = selected_exercise
    st.session_state["last_exercise_type"] = selected_exercise

    st.session_state["target_sets"] = int(
        st.session_state["plan_sets"]
    )

    st.session_state["reps_per_set"] = int(
        st.session_state["plan_reps"]
    )

    st.session_state["reps"] = 0
    st.session_state["current_set_reps"] = 0
    st.session_state["sets_completed"] = 0

    st.session_state["workout_complete"] = False

    st.session_state["last_notified_sets_completed"] = 0
    st.session_state["last_notified_workout_complete"] = False
    st.session_state["last_saved_sets_completed"] = 0

    st.session_state["set_cycle_started_at"] = 0.0

    reset_exercise_metrics()

    st.session_state["workout_started"] = True


# ==========================================
# 3. LIVE METRICS FRAGMENT
# ==========================================

@st.fragment(run_every=0.5)
def render_live_metrics(context, exercise):

    processor = getattr(context, "video_processor", None)

    st.divider()
    st.subheader("Progress")

    # Check camera connection
    if context is None or not context.state.playing:
        st.info("Start the camera to begin live tracking.")
        return

    # Check video processor
    if processor is None:
        st.warning("Waiting for video processor...")
        return

    # Synchronize selected exercise
    processor.set_exercise(exercise)

    latest_metrics = processor.get_latest_metrics()

    if latest_metrics is None:
        st.info(
            "Waiting for pose detection. "
            "Keep your body visible to the camera."
        )
        return

    # Update Streamlit session state
    sync_metrics_update(context)

    # ----------------------------------
    # Workout progress
    # ----------------------------------

    total_reps = st.session_state.get("reps", 0)

    current_set_reps = st.session_state.get(
        "current_set_reps", 0
    )

    reps_per_set = st.session_state.get(
        "reps_per_set", 0
    )

    sets_completed = st.session_state.get(
        "sets_completed", 0
    )

    target_sets = st.session_state.get(
        "target_sets", 0
    )

    st.metric("Total Reps", total_reps)

    st.metric(
        "Current Set Reps",
        f"{current_set_reps}/{reps_per_set}"
    )

    st.metric(
        "Sets Completed",
        f"{sets_completed}/{target_sets}"
    )

    st.divider()

    # ----------------------------------
    # Squat metrics
    # ----------------------------------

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
            st.session_state.get("depth_status", "N/A")
        )

    # ----------------------------------
    # Push-up metrics
    # ----------------------------------

    elif exercise == "Push-ups":

        st.subheader("Push-up Metrics")

        st.metric(
            "Elbow Angle",
            f"{st.session_state.get('elbow_angle', 0)}°"
        )

        st.metric(
            "Body Alignment",
            st.session_state.get("body_alignment", "N/A")
        )

        st.metric(
            "Hip Position",
            st.session_state.get("hip_status", "N/A")
        )

    # ----------------------------------
    # Biceps curl metrics
    # ----------------------------------

    elif exercise == "Bicep Curls (Dumbell)":

        st.subheader("Curl Metrics")

        st.metric(
            "Elbow Angle",
            f"{st.session_state.get('elbow_angle', 0)}°"
        )

        st.metric(
            "Shoulder Stability",
            st.session_state.get("shoulder_status", "N/A")
        )

        st.metric(
            "Swing Detection",
            st.session_state.get("swing_status", "N/A")
        )

    # ----------------------------------
    # Shoulder press metrics
    # ----------------------------------

    elif exercise == "Shoulder Press":

        st.subheader("Shoulder Press Metrics")

        st.metric(
            "Elbow Angle",
            f"{st.session_state.get('elbow_angle', 0)}°"
        )

        st.metric(
            "Arm Extension",
            st.session_state.get("extension_status", "N/A")
        )

        st.metric(
            "Back Arch",
            st.session_state.get("back_arch_status", "N/A")
        )

    # ----------------------------------
    # Lunge metrics
    # ----------------------------------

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
            st.session_state.get("balance_status", "N/A")
        )


# ==========================================
# 4. MAIN APPLICATION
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
        "workout_started", False
    )

    # ======================================
    # 5. SIDEBAR - WORKOUT PLAN
    # ======================================

    with st.sidebar:

        st.title("🏋️ Virtual Trainer")

        if st.session_state.get("username"):
            st.caption(
                f"🙍 Login as {st.session_state.username}"
            )

        st.divider()

        st.subheader("Workout Plan")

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

            st.button(
                "Start Session",
                width="stretch",
                key="start_session_button",
                on_click=start_workout
            )

        else:

            exercise = st.session_state.get(
                "exercise_type", "Squats"
            )

            sets = st.session_state.get("target_sets", 0)
            reps = st.session_state.get("reps_per_set", 0)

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

    # ======================================
    # 6. MAIN APPLICATION AREA
    # ======================================

    st.title("AI Real Time Gym Coach")

    st.markdown(
        "#### Real-time pose detection with proactive AI voice coaching"
    )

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
        # Live metrics refresh
        # ----------------------------------

        if selected_exercise:

            # IMPORTANT:
            # The fragment is called inside the sidebar context.
            # Do not put with st.sidebar inside the fragment.

            with st.sidebar:

                render_live_metrics(
                    context,
                    selected_exercise
                )

    # ======================================
    # 7. WORKOUT HISTORY
    # ======================================
    st.divider()

    st.markdown("#### Workout History")
    user_id=st.session_state.get("user_id",0)
    if isinstance(user_id, int):
        history_rows = get_users_exercises(user_id)
        arr = [
            {
                "Exercise": row['exercise_name'],
                "Reps": row['reps'],
                "Sets": row['sets'],
                "Time (sec)": row['time'],
                "Date": row['created_at']
            }
            for row in history_rows
        ]

        df = pd.DataFrame(arr)

        if not df.empty:
            df["Date"] = pd.to_datetime(df["Date"]).dt.date
            agg_df = df.groupby(["Exercise", "Date"]).agg({
                "Reps": 'sum',
                "Sets": "sum",
                "Time (sec)": "sum"
            }).reset_index()
            agg_df.index += 1
            st.table(agg_df, border="horizontal")
        else:
            st.info("No workout history found.")


    inject_webrtc_styles()


# ==========================================
# 8. RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    main()
