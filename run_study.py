import time
import pygame
import random
import json
from pathlib import Path
import logging
from facecontroller import FaceController
from virtualkeyboard import EnhancedVirtualKeyboard
from study_data_collector import StudyDataCollector, ParticipantProfile
from task_presenter import TaskPresenter

logging.basicConfig(level=logging.INFO)

def load_tasks(path="tasks_demo.json"):
    try:
        tasks = json.loads(Path(path).read_text(encoding="utf-8"))
        # normalize for presenters that expect 'text' instead of 'target'
        for t in tasks:
            if "target" in t and "text" not in t:
                t["text"] = t["target"]
        return tasks
    except Exception:
        # Minimal fallback set so the session still runs
        return [
            {"id":"copy_med_fallback","type":"copy","difficulty":"medium",
             "target":"The quick brown fox jumps over the lazy dog.","text":"The quick brown fox jumps over the lazy dog.","time_limit_s":120},
            {"id":"compose_easy_fallback","type":"compose","difficulty":"easy",
             "prompt":"Write 2–3 sentences about your favorite meal.","min_words":20,"time_limit_s":180},
            {"id":"correct_easy_fallback","type":"correct","difficulty":"easy",
             "target":"We will meet at the park at three o'clock.","text":"We will meet at the park at three o'clock.",
             "corrupted":"We wil meet at the prk at thre oclock.","max_errors":0,"time_limit_s":150},
        ]

def counterbalance(tasks, participant_id):
    rnd = random.Random(str(participant_id))   # deterministic per participant
    buckets = {"copy": [], "compose": [], "correct": []}
    for t in tasks:
        buckets.setdefault(t.get("type","copy"), []).append(t)
    for k in buckets:
        rnd.shuffle(buckets[k])
    interleaved = []
    while any(buckets.values()):
        for k in ("copy","compose","correct"):
            if buckets[k]:
                interleaved.append(buckets[k].pop(0))
    return interleaved

def run_study_session(participant_id: str, condition: str):
    """Run a complete (non-blocking) study session"""

    # --- 0) Collect ALL prompts BEFORE any UI/camera starts ---
    age_group = input("Age group (18-25/26-35/36-45/46+): ").strip()
    gender = input("Gender (M/F/Other): ").strip()
    assistive_tech_user = input("Regular assistive tech user? (y/n): ").strip().lower() == "y"
    dominant_hand = input("Dominant hand (left/right): ").strip()
    visual_acuity = input("Visual acuity (normal/corrected/impaired): ").strip()
 

    profile = ParticipantProfile(
        participant_id=participant_id,
        age_group=age_group,
        gender=gender,
        condition=condition,
        experience_level="novice",
        assistive_tech_user=assistive_tech_user,
        dominant_hand=dominant_hand,
        visual_acuity=visual_acuity,
        session_number=1,
    )

    # --- 1) Initialise data + components (after prompts to avoid blocking UI) ---
    data_collector = StudyDataCollector(participant_id, condition)
    try:
        data_collector.profile = profile
    except Exception:
        pass
    
          # برای لاگ‌Fallback اختیاری (بخش 4)
    

    face_controller = FaceController()
    virtual_keyboard = EnhancedVirtualKeyboard()
    
    virtual_keyboard.set_state_references(
        face_controller.expression_state,
        face_controller.performance_metrics,
        face_controller.calibration_progress,
        face_controller.action_history
    )

    face_controller.virtual_keyboard = virtual_keyboard
    face_controller.data_collector = data_collector
    face_controller.study_mode = True
    face_controller.participant_id = participant_id

    data_collector.virtual_keyboard = virtual_keyboard
    tasks = counterbalance(load_tasks("tasks_demo.json"), participant_id)
    task_presenter = TaskPresenter(virtual_keyboard, data_collector, tasks=tasks)

    virtual_keyboard.data_collector = data_collector
    # Start threads/UI
    face_controller.start()       # camera/landmarks should be in its own thread
    virtual_keyboard.start()      # creates Pygame window on MAIN thread

    print("\n=== STUDY SESSION STARTING ===")
    print(f"Participant: {participant_id}")
    print(f"Condition:   {condition}")
    print("\nINSTRUCTIONS:")
    print("- Press SPACE to begin each task")
    print("- Press ENTER when you complete a task")  # Make this explicit
    print("- Press ESC to quit the session")
    print("\nPress SPACE to begin first task...")

    # --- 2) Main loop ---
    running = True
    clock = pygame.time.Clock()
    FPS = 60
    frame_count = 0
    heartbeat_every_sec = 5
    frames_per_heartbeat = FPS * heartbeat_every_sec

    try:
        while running and getattr(virtual_keyboard, "active", True):
            # IMPORTANT:
            # Only pull KEY/QUIT events here — leave MOUSE events for the keyboard.
            for event in pygame.event.get([pygame.QUIT, pygame.KEYDOWN]):
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False

                    elif event.key == pygame.K_SPACE:
                        # Start next task if none is active
                        task_active = getattr(task_presenter, "task_active", False)
                        if not task_active:
                            started = task_presenter.start_next_task()
                            if not started:
                                print("All tasks completed!")
                                running = False

                    elif event.key == pygame.K_RETURN:
                        # Complete current task if active
                        if getattr(task_presenter, "task_active", False):
                            task_presenter.complete_current_task()
                            print("Task completed. Press SPACE for next task...")

            # Let the VK process mouse events & draw one frame
            virtual_keyboard.run_once()
            if task_presenter.task_active:
                font = pygame.font.SysFont('Arial', 24)
                task_presenter.draw_task_interface(virtual_keyboard.screen, font)
                pygame.display.flip() 

            

            # Safe periodic metrics print (~5s)
            if frame_count % frames_per_heartbeat == 0:
                if hasattr(data_collector, "calculate_realtime_metrics"):
                    try:
                        metrics = data_collector.calculate_realtime_metrics()
                        if metrics:
                            wpm = metrics.get("wpm")
                            avg_lat = metrics.get("avg_latency_ms")
                            if wpm is not None and avg_lat is not None:
                                print(f"WPM: {wpm:.1f} | Latency: {avg_lat:.1f} ms")
                    except Exception:
                        pass

            frame_count = (frame_count + 1) % 1_000_000
            clock.tick(FPS)

    finally:
        # --- 3) Teardown ---
        try:
            face_controller.stop()
        except Exception:
            pass
        try:
            virtual_keyboard.stop()
        except Exception:
            pass

        try:
            report = data_collector.generate_session_report()
        except Exception:
            report = {}

        try:
            data_collector.export_for_analysis()
        except Exception:
            pass

        print("\n=== SESSION COMPLETE ===")
        if report:
            dur = report.get("session_duration_minutes", 0.0)
            print(f"Total duration: {dur:.1f} minutes")
            tp = report.get("task_performance", {})
            if tp:
                avg_wpm = sum(t.get("wpm", 0.0) for t in tp.values()) / max(1, len(tp))
                print(f"Average WPM: {avg_wpm:.1f}")
            err = report.get("error_rate", None)
            if err is not None:
                print(f"Error rate: {err:.1f}%")
        print(f"\nData saved to: study_data/{participant_id}/")



if __name__ == "__main__":
    participant_id = input("Enter participant ID (e.g., P001): ").strip()
    condition = input("Enter condition (motor_impaired/able_bodied/expert): ").strip()
    run_study_session(participant_id, condition)
