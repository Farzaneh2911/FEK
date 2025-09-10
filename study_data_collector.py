import json
import time
import os
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import Dict, List, Any, Optional, Tuple
import statistics
import csv
import threading
from enum import Enum
from typing import Optional

class EventType(Enum):
    """Enumeration of all trackable events"""
    CALIBRATION_START = "calibration_start"
    CALIBRATION_COMPLETE = "calibration_complete"
    EXPRESSION_DETECTED = "expression_detected"
    KEYSTROKE = "keystroke"
    ERROR_CORRECTION = "error_correction"
    MODE_CHANGE = "mode_change"
    TASK_START = "task_start"
    TASK_COMPLETE = "task_complete"
    FALSE_POSITIVE = "false_positive"
    FALSE_NEGATIVE = "false_negative"
    SYSTEM_LATENCY = "system_latency"
    USER_PAUSE = "user_pause"

@dataclass
class ParticipantProfile:
    """Participant demographic and condition data"""
    participant_id: str
    age_group: str  # "18-25", "26-35", etc.
    gender: str
    condition: str  # "motor_impaired", "able_bodied", "expert"
    experience_level: str  # "novice", "intermediate", "expert"
    assistive_tech_user: bool
    dominant_hand: str
    visual_acuity: str
    session_number: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class TaskMetrics:
    """Metrics for a single task"""
    task_id: str
    task_type: str  # "copy", "composition", "correction"
    start_time: float
    end_time: float
    target_text: str
    produced_text: str
    total_keystrokes: int
    error_corrections: int
    wpm: float
    accuracy: float
    completion_rate: float
    completion_rate: float
    difficulty: str = ""
    prompt: str = ""
    time_limit_s: float = 0
    min_words: int = 0    
    expression_usage: Dict[str, int] = field(default_factory=dict)
    latencies: List[float] = field(default_factory=list)

class StudyDataCollector:
    """Comprehensive data collection for user studies"""
    
    def __init__(self, participant_id: str, condition: str = "able_bodied"):
        self.participant_id = participant_id
        self.condition = condition
        self.session_start = time.time()
        
        # Create study data directory structure
        self.base_dir = Path(f"study_data/{participant_id}")
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize data structures
        self.event_log = []
        self.keystroke_log = []
        self.expression_log = []
        self.error_log = []
        self.task_metrics = {}
        self.current_task = None
        
        # Performance tracking
        self.performance_buffer = []
        self.calibration_metrics = {}
        
        # Initialize files
        self._init_log_files()
        
        # Start background metrics calculator
        self.metrics_thread = threading.Thread(target=self._background_metrics, daemon=True)
        self.metrics_thread.start()
        
        print(f"Data collector initialized for participant {participant_id}")
    
    def _init_log_files(self):
        """Initialize CSV and JSON log files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Main event log (JSON)
        self.event_file = self.base_dir / f"events_{timestamp}.json"
        
        # Keystroke log (CSV for easy analysis)
        self.keystroke_file = self.base_dir / f"keystrokes_{timestamp}.csv"
        with open(self.keystroke_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'timestamp', 'key', 'expression', 'latency_ms', 
                'calibration_drift', 'task_id', 'accuracy'
            ])
        
        # Expression detection log
        self.expression_file = self.base_dir / f"expressions_{timestamp}.csv"
        with open(self.expression_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'timestamp', 'expression_type', 'confidence', 
                'threshold', 'duration_ms', 'resulted_in_action'
            ])
    
    def log_event(self, event_type: EventType, data: Dict[str, Any]):
        """Log a general event"""
        event = {
            'timestamp': time.time() - self.session_start,
            'absolute_time': datetime.now().isoformat(),
            'event_type': event_type.value,
            'data': data
        }
        self.event_log.append(event)
        
        # Write immediately for crash safety
        self._write_event_log()
    
    def log_keystroke(self, key: str, expression: str, latency: float, 
                      confidence: float = 0.0):
        """Log keystroke with detailed metrics"""
        timestamp = time.time() - self.session_start
        
        # Calculate current accuracy if in task
        accuracy = self._calculate_current_accuracy() if self.current_task else 0.0
        
        # Calculate calibration drift
        drift = self._calculate_calibration_drift(expression)
        
        keystroke_data = {
            'timestamp': timestamp,
            'key': key,
            'expression': expression,
            'latency_ms': latency * 1000,
            'confidence': confidence,
            'calibration_drift': drift,
            'task_id': self.current_task.task_id if self.current_task else 'free',
            'accuracy': accuracy
        }
        
        self.keystroke_log.append(keystroke_data)
        
        # Write to CSV immediately
        with open(self.keystroke_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp, key, expression, latency * 1000,
                drift, keystroke_data['task_id'], accuracy
            ])
        
        # Update performance buffer for real-time metrics
        self.performance_buffer.append({
            'timestamp': timestamp,
            'latency': latency
        })
    
    def log_expression(self, expression_type: str, confidence: float, 
                      threshold: float, duration: float, resulted_in_action: bool):
        """Log expression detection event"""
        timestamp = time.time() - self.session_start
        
        expression_data = {
            'timestamp': timestamp,
            'expression_type': expression_type,
            'confidence': confidence,
            'threshold': threshold,
            'duration_ms': duration * 1000,
            'resulted_in_action': resulted_in_action
        }
        
        self.expression_log.append(expression_data)
        
        # Write to CSV
        with open(self.expression_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp, expression_type, confidence,
                threshold, duration * 1000, resulted_in_action
            ])

    def start_task(self, task_id: str, task_type: str, target_text: str, difficulty="", prompt="", time_limit_s: Optional[float] = None, min_words: Optional[int] = None):
        """Start tracking a new task"""
        self.current_task = TaskMetrics(
            task_id=task_id,
            task_type=task_type,
            start_time=time.time() - self.session_start,
            end_time=0,
            target_text=target_text,
            produced_text="",
            total_keystrokes=0,
            error_corrections=0,
            wpm=0,
            accuracy=0,
            completion_rate=0,
            difficulty=difficulty,
            prompt=prompt, 
            time_limit_s=time_limit_s or 0,
            min_words=(min_words or 0)
        )
        self.current_task_start_time = time.time()
        
        self.log_event(EventType.TASK_START, {
            'task_id': task_id,
            'task_type': task_type,
            'target_text': target_text
        })
    
    def end_task(self, produced_text: str):
        """Complete current task and calculate metrics"""
        if not self.current_task:
            return
        
        self.current_task.end_time = time.time() - self.session_start
        self.current_task.produced_text = produced_text
        
        # Calculate task metrics
        duration_minutes = (self.current_task.end_time - self.current_task.start_time) / 60
        words = len(produced_text.split())
        self.current_task.wpm = words / duration_minutes if duration_minutes > 0 else 0
        
        # Calculate accuracy using Levenshtein distance
        self.current_task.accuracy = self._calculate_accuracy(
            self.current_task.target_text,
            produced_text
        )
        
        # Calculate completion rate
        self.current_task.completion_rate = min(
            len(produced_text) / len(self.current_task.target_text), 1.0
        ) * 100
        
        # Count keystrokes and corrections from log
        task_keystrokes = [k for k in self.keystroke_log 
                          if k.get('task_id') == self.current_task.task_id]
        self.current_task.total_keystrokes = len(task_keystrokes)
        self.current_task.error_corrections = sum(
            1 for k in task_keystrokes if k['key'] in ['backspace', 'delete']
        )
        
        # Expression usage distribution
        for keystroke in task_keystrokes:
            expr = keystroke['expression']
            self.current_task.expression_usage[expr] = \
                self.current_task.expression_usage.get(expr, 0) + 1
        
        # Store task metrics
        self.task_metrics[self.current_task.task_id] = self.current_task
        
        self.log_event(EventType.TASK_COMPLETE, asdict(self.current_task))
        
        # Reset current task
        self.current_task = None
    
    def log_calibration(self, expression: str, baseline: float, samples: List[float]):
        """Log calibration completion for an expression"""
        self.calibration_metrics[expression] = {
            'baseline': baseline,
            'std_dev': statistics.stdev(samples) if len(samples) > 1 else 0,
            'samples': len(samples),
            'timestamp': time.time() - self.session_start
        }
        
        self.log_event(EventType.CALIBRATION_COMPLETE, {
            'expression': expression,
            'baseline': baseline,
            'std_dev': self.calibration_metrics[expression]['std_dev'],
            'samples': len(samples)
        })
    
    def log_false_positive(self, expression: str, confidence: float):
        """Log false positive detection"""
        self.error_log.append({
            'type': 'false_positive',
            'expression': expression,
            'confidence': confidence,
            'timestamp': time.time() - self.session_start
        })
        
        self.log_event(EventType.FALSE_POSITIVE, {
            'expression': expression,
            'confidence': confidence
        })
    
    def log_false_negative(self, intended_expression: str):
        """Log false negative (missed detection)"""
        self.error_log.append({
            'type': 'false_negative',
            'intended_expression': intended_expression,
            'timestamp': time.time() - self.session_start
        })
        
        self.log_event(EventType.FALSE_NEGATIVE, {
            'intended_expression': intended_expression
        })
    
    def calculate_realtime_metrics(self) -> Dict[str, float]:
        """Calculate real-time performance metrics"""
        current_time = time.time() - self.session_start
        
        # WPM calculation (last 30 seconds)
        recent_keystrokes = [k for k in self.keystroke_log 
                            if current_time - k['timestamp'] <= 30]
        
        if len(recent_keystrokes) >= 5:  # Need minimum keystrokes
            # Count actual character keys (not backspace/delete)
            char_keys = [k for k in recent_keystrokes 
                        if k['key'] not in ['backspace', 'delete']]
            
            # Approximate words (5 characters per word)
            words = len(char_keys) / 5
            time_span = 0.5  # 30 seconds in minutes
            wpm = words / time_span
        else:
            wpm = 0
        
        # Average latency (last 10 keystrokes)
        recent_latencies = [k['latency_ms'] for k in self.keystroke_log[-10:]]
        avg_latency = statistics.mean(recent_latencies) if recent_latencies else 0
        
        # Error rate
        total_keys = len(self.keystroke_log)
        error_keys = sum(1 for k in self.keystroke_log 
                        if k['key'] in ['backspace', 'delete'])
        error_rate = (error_keys / total_keys * 100) if total_keys > 0 else 0
        
        # Expression distribution
        expression_counts = {}
        for k in self.keystroke_log:
            expr = k['expression']
            expression_counts[expr] = expression_counts.get(expr, 0) + 1
        
        return {
            'wpm': wpm,
            'avg_latency_ms': avg_latency,
            'error_rate': error_rate,
            'total_keystrokes': total_keys,
            'session_duration_min': current_time / 60,
            'expression_distribution': expression_counts
        }
    
    def _calculate_accuracy(self, target: str, produced: str) -> float:
        """Calculate accuracy using Levenshtein distance"""
        if not target:
            return 100.0
        
        # Levenshtein distance implementation
        m, n = len(target), len(produced)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j
        
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if target[i-1] == produced[j-1]:
                    dp[i][j] = dp[i-1][j-1]
                else:
                    dp[i][j] = 1 + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
        
        distance = dp[m][n]
        max_len = max(m, n)
        accuracy = ((max_len - distance) / max_len * 100) if max_len > 0 else 100
        
        return max(0, accuracy)
    
    def _calculate_current_accuracy(self) -> float:
        """Calculate current accuracy for ongoing task"""
        if not self.current_task or not self.virtual_keyboard:
            return 0.0
        
        # Get actual typed text from keyboard
        produced = self.virtual_keyboard.text_buffer
        target = self.current_task.target_text
        
        # Only calculate for the portion typed so far
        comparison_length = min(len(produced), len(target))
        if comparison_length == 0:
            return 100.0
            
        matches = sum(1 for i in range(comparison_length) 
                    if i < len(produced) and i < len(target) and produced[i] == target[i])
        return (matches / comparison_length) * 100

    
    def _calculate_calibration_drift(self, expression: str) -> float:
        """Calculate drift from initial calibration baseline"""
        if expression not in self.calibration_metrics:
            return 0.0
        
        # This would need current threshold from settings manager
        # For now, return placeholder
        return 0.0
    
    def _background_metrics(self):
        """Background thread for periodic metrics calculation"""
        while True:
            time.sleep(5)  # Calculate every 5 seconds
            
            # Clean old performance buffer entries (keep last minute)
            current_time = time.time() - self.session_start
            self.performance_buffer = [
                p for p in self.performance_buffer 
                if current_time - p['timestamp'] <= 60
            ]
    
    def _write_event_log(self):
        """Write event log to JSON file"""
        with open(self.event_file, 'w') as f:
            json.dump({
                'participant_id': self.participant_id,
                'condition': self.condition,
                'session_start': datetime.fromtimestamp(
                    self.session_start
                ).isoformat(),
                'events': self.event_log
            }, f, indent=2)
    
    def generate_session_report(self) -> Dict[str, Any]:
        """Generate comprehensive session report"""
        session_duration = time.time() - self.session_start
        
        # Calculate overall metrics
        total_keystrokes = len(self.keystroke_log)
        total_errors = sum(1 for k in self.keystroke_log 
                          if k['key'] in ['backspace', 'delete'])
        
        # Expression usage statistics
        expression_stats = {}
        for k in self.keystroke_log:
            expr = k['expression']
            if expr not in expression_stats:
                expression_stats[expr] = {
                    'count': 0,
                    'latencies': []
                }
            expression_stats[expr]['count'] += 1
            expression_stats[expr]['latencies'].append(k['latency_ms'])
        
        # Calculate per-expression metrics
        for expr in expression_stats:
            latencies = expression_stats[expr]['latencies']
            expression_stats[expr]['avg_latency'] = statistics.mean(latencies)
            expression_stats[expr]['std_latency'] = statistics.stdev(latencies) if len(latencies) > 1 else 0
        
        # Task performance summary
        task_summary = {}
        for task_id, metrics in self.task_metrics.items():
            task_summary[task_id] = {
                'wpm': metrics.wpm,
                'accuracy': metrics.accuracy,
                'completion_rate': metrics.completion_rate,
                'duration': metrics.end_time - metrics.start_time,
                'error_rate': (metrics.error_corrections / metrics.total_keystrokes * 100)
                            if metrics.total_keystrokes > 0 else 0
            }
        
        report = {
            'participant_id': self.participant_id,
            'condition': self.condition,
            'session_duration_minutes': session_duration / 60,
            'total_keystrokes': total_keystrokes,
            'total_errors': total_errors,
            'error_rate': (total_errors / total_keystrokes * 100) if total_keystrokes > 0 else 0,
            'expression_statistics': expression_stats,
            'task_performance': task_summary,
            'calibration_metrics': self.calibration_metrics,
            'false_positives': sum(1 for e in self.error_log if e['type'] == 'false_positive'),
            'false_negatives': sum(1 for e in self.error_log if e['type'] == 'false_negative')
        }
        
        # Save report
        report_file = self.base_dir / f"session_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return report
    
    def export_for_analysis(self):
        """Export data in formats suitable for statistical analysis"""
        # Export to CSV for SPSS/R
        analysis_file = self.base_dir / "analysis_data.csv"
        
        with open(analysis_file, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'participant_id', 'condition', 'task_id', 'task_type',
                'wpm', 'accuracy', 'completion_rate', 'error_rate',
                'avg_latency', 'session_time'
            ])
            
            # Write task data
            for task_id, metrics in self.task_metrics.items():
                writer.writerow([
                    self.participant_id,
                    self.condition,
                    task_id,
                    metrics.task_type,
                    metrics.wpm,
                    metrics.accuracy,
                    metrics.completion_rate,
                    (metrics.error_corrections / metrics.total_keystrokes * 100)
                    if metrics.total_keystrokes > 0 else 0,
                    statistics.mean(metrics.latencies) if metrics.latencies else 0,
                    metrics.end_time - metrics.start_time
                ])
        
        print(f"Analysis data exported to {analysis_file}")
    
    def save_participant_profile(self, profile):
        profile_file = self.base_dir / "participant_profile.json"
        with open(profile_file, 'w') as f:
            json.dump(asdict(profile), f, indent=2)
