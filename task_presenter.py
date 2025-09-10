import time
import pygame

class TaskPresenter:
    """Present study tasks and track progress"""
    STUDY_TASKS = [
        {
            'id': 'pangram_1',
            'type': 'copy',
            'text': 'The quick brown fox, jumps over the lazy dog.',
            'instruction': 'Please type the following text exactly as shown:'
        },
        {
            'id': 'pangram_2', 
            'type': 'copy',
            'text': 'pack my box with five dozen liquor jugs',
            'instruction': 'Please type the following text exactly as shown:'
        },
        {
            'id': 'composition_1',
            'type': 'compose',
            'text': '',  # Free text
            'instruction': 'Please describe your ideal vacation (minimum 20 words):'
        },
        {
            'id': 'correction_1',
            'type': 'correct',
            'text': 'the quikc brown fox jumsp over the lzay dog',
            'target': 'the quick brown fox jumps over the lazy dog',
            'instruction': 'Please correct the errors in the following text:'
        }
    ]
    
    def __init__(self, virtual_keyboard, data_collector, tasks=None):
        self.virtual_keyboard = virtual_keyboard
        self.data_collector = data_collector
        default_tasks = getattr(self, "STUDY_TASKS", [])
        self.tasks = list(tasks) if tasks is not None else list(default_tasks)
        self.task_index = -1
        self.task_active = False
        self.current_task = None
        self.task_completed_recently = False
        self.current_task = None
        self.task_start_time = None
        
    def start_next_task(self):
        """Start the next task in sequence"""
        if self.task_active:
            return False
        self.task_index += 1
        if self.task_index >= len(self.tasks):
            return False
        t = self.tasks[self.task_index]
        self.current_task = t
        self.task_completed_recently = False
        self.task_start_time = time.time()
      
        ttype = t.get("type", "copy")

        # Normalize fields
        target = t.get("target", t.get("text", ""))          # copy/correct target
        corrupted = t.get("corrupted", t.get("text", ""))     # starting text for 'correct'
        prompt = t.get("prompt", t.get("instruction", ""))    # compose prompt
        min_words = t.get("min_words", 20 if ttype == "compose" else 0)
        # Reset editing buffer per type
        # Prep buffer per type
        if ttype in ("copy", "compose"):
            self.virtual_keyboard.text_buffer = ""
        elif ttype == "correct":
            self.virtual_keyboard.text_buffer = corrupted
        # Notify collector
        # Build common args
        kwargs = dict(
            task_id=t.get("id", f"task_{self.task_index}"),
            task_type=ttype,
            target_text=t.get("target", ""),
            difficulty=t.get("difficulty", ""),
            prompt=t.get("prompt", ""),
            time_limit_s=t.get("time_limit_s")
        )

        # Try to pass min_words if present; fall back if collector doesn't accept it
        try:
            if "min_words" in t and t["min_words"] is not None:
                self.data_collector.start_task(**kwargs, min_words=t["min_words"])
            else:
                self.data_collector.start_task(**kwargs)
        except TypeError:
            # Older collectors without min_words
            self.data_collector.start_task(**kwargs)

        self.task_active = True
        return True

    
    def complete_current_task(self):
        """Mark current task as complete"""
        if self.task_active and self.data_collector:
            # Capture what was actually typed
            produced_text = self.virtual_keyboard.text_buffer
            print(f"Task completed. Typed: '{produced_text}'")
            
            # Log the task completion with the actual text
            self.data_collector.end_task(produced_text)
            self.task_active = False
            
            # Clear the buffer for next task
            self.virtual_keyboard.text_buffer = ""
        if not self.task_active or not self.current_task:
            return
        produced_text = self.virtual_keyboard.text_buffer
        self.data_collector.end_task(produced_text)   # ← single API
        self.task_active = False
        self.virtual_keyboard.text_buffer = ""
        
        
            
    def draw_task_interface(self, screen, font):
        """Draw task instruction and progress"""
        if not self.task_active or not self.current_task:
           return
        t = self.current_task
        ttype = t.get("type", "copy")
        diff  = t.get("difficulty", "")

        header = f"{ttype.upper()}  |  {diff}"
        screen.blit(font.render(header, True, (0,0,0)), (50, 20))

        if ttype == "copy":
            target = t.get("target", t.get("text", ""))
            screen.blit(font.render("Copy exactly:", True, (0,0,0)), (50, 50))
            screen.blit(font.render(target, True, (50,50,50)), (50, 80))

            typed = self.virtual_keyboard.text_buffer
            # simple per-char coloring (optional)
            x = 50
            for i, ch in enumerate(typed):
                col = (0,200,0) if i < len(target) and ch == target[i] else (200,0,0)
                screen.blit(font.render(ch, True, col), (x, 110))
                x += 12

            if typed == target and not self.task_completed_recently:
                self.complete_current_task()
                self.task_completed_recently = True

        elif ttype == "compose":
            prompt = t.get("prompt", t.get("instruction", ""))
            screen.blit(font.render("Write:", True, (0,0,0)), (50, 50))
            screen.blit(font.render(prompt, True, (50,50,50)), (50, 80))
            wc = len(self.virtual_keyboard.text_buffer.strip().split())
            mw = t.get("min_words", 20)
            screen.blit(font.render(f"Words: {wc}/{mw}  (press ENTER to submit)", True, (0,0,0)), (50, 110))

        elif ttype == "correct":
            target = t.get("target", t.get("text", ""))
            screen.blit(font.render("Fix errors:", True, (0,0,0)), (50, 50))
            screen.blit(font.render("Target:", True, (80,80,80)), (50, 80))
            screen.blit(font.render(target, True, (80,80,80)), (50, 110))
            screen.blit(font.render("Press ENTER to submit", True, (0,0,0)), (50, 140))

        # Time remaining
        limit = t.get("time_limit_s")
        if limit and self.task_start_time:
            remaining = max(0, int(limit - (time.time() - self.task_start_time)))
            screen.blit(font.render(f"Time left: {remaining}s", True, (150,0,0)),
                        (50, screen.get_height() - 40))