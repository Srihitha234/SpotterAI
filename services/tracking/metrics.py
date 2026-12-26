
import streamlit as st
from services.config.workout_config import METRICS_FIELDS


def sync_metrics_update(context):

    if not context or not hasattr(context, "state"):
        return

    if not context.state.playing:
        return

    processor = getattr(context, "video_processor", None)

    if processor is None:
        return

    # Get the active exercise
    exercise = st.session_state.get("exercise_type")

    if not exercise:
        return

    # Synchronize the video processor
    processor.set_exercise(exercise)

    if processor.get_exercise() != exercise:
        return

    # Get latest metrics
    latest_metrics = processor.get_latest_metrics()

    if not latest_metrics:
        return

    # Update total repetitions
    total_reps = latest_metrics.get("reps", 0)

    st.session_state.reps = total_reps

    # --------------------------------
    # Calculate set progress
    # --------------------------------

    reps_per_set = st.session_state.get("reps_per_set", 0)
    target_sets = st.session_state.get("target_sets", 0)

    if reps_per_set > 0:

        total_target_reps = reps_per_set * target_sets

        # Prevent progress from exceeding the workout target
        completed_reps = min(total_reps, total_target_reps)

        sets_completed = completed_reps // reps_per_set
        current_set_reps = completed_reps % reps_per_set

        st.session_state.sets_completed = sets_completed
        st.session_state.current_set_reps = current_set_reps

        # Check workout completion
        if completed_reps >= total_target_reps and total_target_reps > 0:
            st.session_state.workout_complete = True

    # --------------------------------
    # Update exercise-specific metrics
    # --------------------------------

    fields = METRICS_FIELDS.get(exercise)

    if not fields:
        return

    for key, default in fields.items():
        st.session_state[key] = latest_metrics.get(key, default)
    reps_per_set = st.session_state.get("reps_per_set", 0)
    target_sets = st.session_state.get("target_sets", 0)

    if reps is not None and reps_per_set > 0 and target_sets > 0:
        sets_completed = reps // reps_per_set
        current_set_reps = reps % reps_per_set
        workout_completed = sets_completed >= target_sets 
    else:
        sets_completed = 0
        current_set_reps = 0
        workout_completed = False

    st.session_state.sets_completed = sets_completed
    st.session_state.current_set_reps = current_set_reps
    st.session_state.workout_completed = workout_completed