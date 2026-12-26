
import streamlit as st
from services.config.workout_config import METRICS_FIELDS
import time
from services.persistance.exercise_repository import add_exercise
def sync_metrics_update(context):

    if not context or not hasattr(context, "state"):
        return

    if not context.state.playing:
        return

    processor = getattr(context, "video_processor", None)

    if processor is None:
        return

    # --------------------------------
    # 1. Get active exercise
    # --------------------------------

    exercise = st.session_state.get("exercise_type")

    if not exercise:
        return

    # --------------------------------
    # 2. Synchronize video processor
    # --------------------------------

    processor.set_exercise(exercise)

    if processor.get_exercise() != exercise:
        return

    # --------------------------------
    # 3. Get latest metrics
    # --------------------------------

    latest_metrics = processor.get_latest_metrics()

    if not latest_metrics:
        return

    # --------------------------------
    # 4. Update total repetitions
    # --------------------------------

    total_reps = latest_metrics.get("reps", 0)

    st.session_state.reps = total_reps

    # --------------------------------
    # 5. Calculate set progress
    # --------------------------------

    reps_per_set = st.session_state.get(
        "reps_per_set", 0
    )

    target_sets = st.session_state.get(
        "target_sets", 0
    )

    if reps_per_set > 0 and target_sets > 0:

        total_target_reps = reps_per_set * target_sets

        completed_reps = min(
            total_reps,
            total_target_reps
        )

        sets_completed = completed_reps // reps_per_set

        current_set_reps = completed_reps % reps_per_set

        workout_complete = (
            completed_reps >= total_target_reps
        )

    else:

        sets_completed = 0
        current_set_reps = 0
        workout_complete = False

    st.session_state.sets_completed = sets_completed

    st.session_state.current_set_reps = current_set_reps

    st.session_state.workout_complete = workout_complete

    # --------------------------------
    # 6. Update exercise-specific metrics
    # --------------------------------

    fields = METRICS_FIELDS.get(exercise)

    if not fields:
        return

    for key, default in fields.items():

        st.session_state[key] = latest_metrics.get(
            key,
            default
        )
    last_saved_sets = st.session_state.get("last_saved_sets_completed", 0)
    if target_sets > 0 and reps_per_set > 0 and sets_completed > last_saved_sets:
        newly_completed = sets_completed - last_saved_sets
        now_ts = time.time()
        started_at = st.session_state.get("set_cycle_started_at", now_ts)
        time_taken = now_ts - started_at
        user_id = st.session_state.get("user_id", 0)

        add_exercise(user_id, exercise, newly_completed * reps_per_set, newly_completed, time_taken)
        st.session_state.set_cycle_started_at = now_ts
        st.session_state.last_saved_sets_completed = sets_completed

