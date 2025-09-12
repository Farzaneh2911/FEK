import tkinter as tk
from tkinter import ttk, messagebox
import json
import csv
from datetime import datetime
from pathlib import Path

class SimpleQuestionnaire:
    """Simple post-session questionnaire GUI"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Post-Session Questionnaire")
        self.root.geometry("800x600")
        
        # Data storage
        self.responses = {}
        self.participant_id = tk.StringVar()
        self.session_id = tk.StringVar()
        
        # Questions and scales
        self.questions = {
            'fatigue': {
                'text': "How tired did you feel after this session?",
                'scale': (1, 10),
                'labels': ('Not tired at all', 'Extremely tired')
            },
            'difficulty': {
                'text': "How difficult was it to control your facial expressions?",
                'scale': (1, 10),
                'labels': ('Very easy', 'Very difficult')
            },
            'comfort': {
                'text': "How comfortable was the typing experience?",
                'scale': (1, 10),
                'labels': ('Very uncomfortable', 'Very comfortable')
            },
            'would_use': {
                'text': "Would you use this system for daily tasks?",
                'scale': (1, 10),
                'labels': ('Definitely not', 'Definitely yes')
            },
            'frustration': {
                'text': "How frustrated did you feel during the session?",
                'scale': (1, 10),
                'labels': ('Not frustrated at all', 'Extremely frustrated')
            },
            'mental_effort': {
                'text': "How much mental effort did the task require?",
                'scale': (1, 10),
                'labels': ('Very little', 'Very much')
            }
        }
        
        self.scale_vars = {}
        self.expression_var = tk.StringVar()
        self.suggestions_text = None
        
        self.create_interface()
    
    def create_interface(self):
        """Create the questionnaire interface"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="Post-Session Questionnaire", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Participant info
        info_frame = ttk.LabelFrame(main_frame, text="Session Information", padding="10")
        info_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 20))
        
        ttk.Label(info_frame, text="Participant ID:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(info_frame, textvariable=self.participant_id, width=15).grid(row=0, column=1, padx=(5, 20))
        
        ttk.Label(info_frame, text="Session ID:").grid(row=0, column=2, sticky=tk.W)
        ttk.Entry(info_frame, textvariable=self.session_id, width=15).grid(row=0, column=3, padx=(5, 0))
        
        # Questions frame
        questions_frame = ttk.LabelFrame(main_frame, text="Please rate your experience", padding="10")
        questions_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 20))
        
        row = 0
        for question_id, question_data in self.questions.items():
            self.create_scale_question(questions_frame, row, question_id, question_data)
            row += 1
        
        # Expression preference
        expr_frame = ttk.LabelFrame(main_frame, text="Expression Preference", padding="10")
        expr_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 20))
        
        ttk.Label(expr_frame, text="Which expression was most difficult to use?").grid(row=0, column=0, sticky=tk.W, pady=(0, 10))
        
        expressions = ['smile', 'eyebrow_raise', 'left_wink', 'right_wink', 'lip_bite', 'lip_pucker']
        for i, expr in enumerate(expressions):
            ttk.Radiobutton(expr_frame, text=expr.replace('_', ' ').title(), 
                           variable=self.expression_var, value=expr).grid(row=1, column=i, sticky=tk.W, padx=(0, 10))
        
        # Suggestions
        suggestions_frame = ttk.LabelFrame(main_frame, text="Additional Feedback", padding="10")
        suggestions_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 20))
        
        ttk.Label(suggestions_frame, text="Any suggestions for improvement:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        self.suggestions_text = tk.Text(suggestions_frame, height=4, width=70)
        self.suggestions_text.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=3, pady=20)
        
        ttk.Button(button_frame, text="Submit", command=self.submit_questionnaire).grid(row=0, column=0, padx=(0, 10))
        ttk.Button(button_frame, text="Clear", command=self.clear_form).grid(row=0, column=1, padx=(10, 0))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
    
    def create_scale_question(self, parent, row, question_id, question_data):
        """Create a scale question with radio buttons"""
        # Question text
        question_label = ttk.Label(parent, text=question_data['text'], font=('Arial', 10, 'bold'))
        question_label.grid(row=row*3, column=0, columnspan=10, sticky=tk.W, pady=(10, 5))
        
        # Scale
        scale_frame = ttk.Frame(parent)
        scale_frame.grid(row=row*3+1, column=0, columnspan=10, sticky=tk.W, pady=(0, 5))
        
        self.scale_vars[question_id] = tk.IntVar()
        
        # Radio buttons for scale
        scale_min, scale_max = question_data['scale']
        for i in range(scale_min, scale_max + 1):
            ttk.Radiobutton(scale_frame, text=str(i), 
                           variable=self.scale_vars[question_id], 
                           value=i).grid(row=0, column=i-scale_min, padx=5)
        
        # Scale labels
        labels_frame = ttk.Frame(parent)
        labels_frame.grid(row=row*3+2, column=0, columnspan=10, sticky=tk.W, pady=(0, 10))
        
        ttk.Label(labels_frame, text=question_data['labels'][0], font=('Arial', 8)).grid(row=0, column=0, sticky=tk.W)
        ttk.Label(labels_frame, text=question_data['labels'][1], font=('Arial', 8)).grid(row=0, column=1, sticky=tk.E, padx=(200, 0))
    
    def submit_questionnaire(self):
        """Submit the questionnaire responses"""
        # Validate required fields
        if not self.participant_id.get() or not self.session_id.get():
            messagebox.showerror("Error", "Please enter participant ID and session ID")
            return
        
        # Check if all questions are answered
        for question_id in self.questions.keys():
            if not self.scale_vars[question_id].get():
                messagebox.showerror("Error", f"Please answer all questions (missing: {question_id})")
                return
        
        # Collect responses
        self.responses = {
            'participant_id': self.participant_id.get(),
            'session_id': self.session_id.get(),
            'timestamp': datetime.now().isoformat(),
            'fatigue_rating': self.scale_vars['fatigue'].get(),
            'difficulty_rating': self.scale_vars['difficulty'].get(),
            'comfort_rating': self.scale_vars['comfort'].get(),
            'would_use_rating': self.scale_vars['would_use'].get(),
            'frustration_rating': self.scale_vars['frustration'].get(),
            'mental_effort_rating': self.scale_vars['mental_effort'].get(),
            'most_difficult_expression': self.expression_var.get(),
            'suggestions': self.suggestions_text.get("1.0", tk.END).strip()
        }
        
        # Save responses
        self.save_responses()
        
        messagebox.showinfo("Success", "Questionnaire submitted successfully!")
        self.clear_form()
    
    def save_responses(self):
        """Save responses to JSON and CSV files"""
        # Create output directory
        output_dir = Path("questionnaire_responses")
        output_dir.mkdir(exist_ok=True)
        
        # Save individual response as JSON
        json_filename = output_dir / f"response_{self.responses['participant_id']}_{self.responses['session_id']}.json"
        with open(json_filename, 'w') as f:
            json.dump(self.responses, f, indent=2)
        
        # Append to CSV file
        csv_filename = output_dir / "all_responses.csv"
        
        # Check if CSV exists and write header if needed
        write_header = not csv_filename.exists()
        
        with open(csv_filename, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=self.responses.keys())
            if write_header:
                writer.writeheader()
            writer.writerow(self.responses)
        
        print(f"Response saved: {json_filename}")
    
    def clear_form(self):
        """Clear all form fields"""
        self.participant_id.set("")
        self.session_id.set("")
        
        for var in self.scale_vars.values():
            var.set(0)
        
        self.expression_var.set("")
        
        if self.suggestions_text:
            self.suggestions_text.delete("1.0", tk.END)
    
    def run(self):
        """Run the questionnaire application"""
        self.root.mainloop()

class QuestionnaireAnalyzer:
    """Analyze collected questionnaire responses"""
    
    def __init__(self, responses_file="questionnaire_responses/all_responses.csv"):
        self.responses_file = responses_file
        self.responses_df = None
    
    def load_responses(self):
        """Load questionnaire responses from CSV"""
        try:
            self.responses_df = pd.read_csv(self.responses_file)
            print(f"Loaded {len(self.responses_df)} questionnaire responses")
            return True
        except FileNotFoundError:
            print(f"No questionnaire responses found at {self.responses_file}")
            return False
    
    def analyze_responses(self):
        """Analyze questionnaire responses"""
        if self.responses_df is None or len(self.responses_df) == 0:
            return {}
        
        analysis = {
            'response_count': len(self.responses_df),
            'ratings_summary': {
                'fatigue': {
                    'mean': self.responses_df['fatigue_rating'].mean(),
                    'std': self.responses_df['fatigue_rating'].std(),
                    'median': self.responses_df['fatigue_rating'].median()
                },
                'difficulty': {
                    'mean': self.responses_df['difficulty_rating'].mean(),
                    'std': self.responses_df['difficulty_rating'].std(),
                    'median': self.responses_df['difficulty_rating'].median()
                },
                'comfort': {
                    'mean': self.responses_df['comfort_rating'].mean(),
                    'std': self.responses_df['comfort_rating'].std(),
                    'median': self.responses_df['comfort_rating'].median()
                },
                'would_use': {
                    'mean': self.responses_df['would_use_rating'].mean(),
                    'std': self.responses_df['would_use_rating'].std(),
                    'median': self.responses_df['would_use_rating'].median()
                },
                'frustration': {
                    'mean': self.responses_df['frustration_rating'].mean(),
                    'std': self.responses_df['frustration_rating'].std(),
                    'median': self.responses_df['frustration_rating'].median()
                },
                'mental_effort': {
                    'mean': self.responses_df['mental_effort_rating'].mean(),
                    'std': self.responses_df['mental_effort_rating'].std(),
                    'median': self.responses_df['mental_effort_rating'].median()
                }
            },
            'expression_difficulty': self.responses_df['most_difficult_expression'].value_counts().to_dict(),
            'common_suggestions': self._analyze_suggestions()
        }
        
        return analysis
    
    def _analyze_suggestions(self):
        """Analyze open-text suggestions"""
        suggestions = self.responses_df['suggestions'].dropna()
        
        # Simple keyword frequency analysis
        all_text = ' '.join(suggestions.str.lower())
        words = all_text.split()
        
        # Filter out common words
        common_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'a', 'an']
        filtered_words = [word for word in words if word not in common_words and len(word) > 2]
        
        from collections import Counter
        word_freq = Counter(filtered_words).most_common(10)
        
        return {
            'total_suggestions': len(suggestions),
            'common_themes': word_freq,
            'sample_suggestions': suggestions.head(3).tolist()
        }
    
    def create_analysis_report(self):
        """Create analysis report"""
        if not self.load_responses():
            return {}
        
        analysis = self.analyze_responses()
        
        print("\n=== QUESTIONNAIRE ANALYSIS REPORT ===")
        print(f"Total responses: {analysis['response_count']}")
        
        ratings = analysis['ratings_summary']
        print(f"\nSubjective Ratings (1-10 scale):")
        print(f"Fatigue: {ratings['fatigue']['mean']:.1f} (±{ratings['fatigue']['std']:.1f})")
        print(f"Difficulty: {ratings['difficulty']['mean']:.1f} (±{ratings['difficulty']['std']:.1f})")
        print(f"Comfort: {ratings['comfort']['mean']:.1f} (±{ratings['comfort']['std']:.1f})")
        print(f"Would use daily: {ratings['would_use']['mean']:.1f} (±{ratings['would_use']['std']:.1f})")
        print(f"Frustration: {ratings['frustration']['mean']:.1f} (±{ratings['frustration']['std']:.1f})")
        print(f"Mental effort: {ratings['mental_effort']['mean']:.1f} (±{ratings['mental_effort']['std']:.1f})")
        
        print(f"\nMost difficult expressions:")
        for expr, count in analysis['expression_difficulty'].items():
            print(f"  {expr}: {count} participants")
        
        # Save analysis
        with open('questionnaire_analysis.json', 'w') as f:
            json.dump(analysis, f, indent=2, default=str)
        
        return analysis

# Email template generator
def generate_questionnaire_emails(participant_ids):
    """Generate email templates for questionnaire distribution"""
    
    email_template = """Subject: Quick Follow-up Survey - Facial Expression Typing Study

Dear Participant {participant_id},

Thank you for participating in our facial expression typing study. We need your feedback to complete our evaluation.

Please complete this brief questionnaire about your experience by running the questionnaire application or visiting our online form.

The questionnaire takes about 5 minutes and covers:
- Your fatigue level during the session
- Difficulty of controlling facial expressions  
- Comfort of the typing experience
- Whether you would use the system daily
- Which expressions were most challenging
- Suggestions for improvement

Your participation is voluntary, but your feedback is valuable for improving the system.

Best regards,
Research Team

---
Technical note: Run the questionnaire application provided or contact us for an online link.
"""

    for participant_id in participant_ids:
        email_content = email_template.format(participant_id=participant_id)
        
        filename = f"questionnaire_email_{participant_id}.txt"
        with open(filename, 'w') as f:
            f.write(email_content)
        
        print(f"Generated email template: {filename}")

# Integration with your study
def integrate_questionnaire_with_study():
    """Integration instructions for your study framework"""
    
    integration_code = '''
# Add this to your run_study.py after each session:

from questionnaire_system import SimpleQuestionnaire
import threading

def collect_post_session_feedback(participant_id, session_id):
    """Collect post-session questionnaire data"""
    
    def run_questionnaire():
        app = SimpleQuestionnaire()
        # Pre-fill participant info
        app.participant_id.set(participant_id)
        app.session_id.set(session_id)
        app.run()
    
    # Run questionnaire in separate thread to not block main application
    questionnaire_thread = threading.Thread(target=run_questionnaire)
    questionnaire_thread.start()
    
    return questionnaire_thread

# Usage in your study session:
# After session completion
questionnaire_thread = collect_post_session_feedback(participant_id, session_id)
print("Questionnaire launched - participant can complete when ready")
'''
    
    with open('questionnaire_integration.py', 'w') as f:
        f.write(integration_code)
    
    print("Integration code saved to questionnaire_integration.py")

if __name__ == "__main__":
    import pandas as pd
    
    # Run questionnaire application
    print("Choose an option:")
    print("1. Run questionnaire GUI")
    print("2. Analyze existing responses")
    print("3. Generate email templates")
    
    choice = input("Enter choice (1-3): ").strip()
    
    if choice == "1":
        app = SimpleQuestionnaire()
        app.run()
    
    elif choice == "2":
        analyzer = QuestionnaireAnalyzer()
        analysis = analyzer.create_analysis_report()
    
    elif choice == "3":
        # Example participant IDs - replace with your actual IDs
        participant_ids = [f"P{i:03d}" for i in range(1, 21)]  # P001 to P020
        generate_questionnaire_emails(participant_ids)
        integrate_questionnaire_with_study()
    
    else:
        print("Invalid choice")