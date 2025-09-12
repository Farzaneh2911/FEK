import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import pearsonr, spearmanr
import json
import glob
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class PerformanceBasedEvaluator:
    """Evaluation using performance metrics and simple subjective measures"""
    
    def __init__(self, data_dir: str = "study_data"):
        self.data_dir = Path(data_dir)
        self.participants_data = {}
        self.aggregate_data = {}
        
    def load_participant_data(self):
        """Load all participant data files"""
        print("Loading participant data...")
        
        participant_dirs = [d for d in self.data_dir.iterdir() if d.is_dir()]
        
        for participant_dir in participant_dirs:
            participant_id = participant_dir.name
            
            try:
                # Load keystrokes for performance analysis
                keystroke_files = list(participant_dir.glob("keystrokes_*.csv"))
                expressions_files = list(participant_dir.glob("expressions_*.csv"))
                session_files = list(participant_dir.glob("session_report_*.json"))
                
                participant_data = {
                    'keystrokes': [],
                    'expressions': [],
                    'sessions': []
                }
                
                for file in keystroke_files:
                    df = pd.read_csv(file)
                    df['participant_id'] = participant_id
                    participant_data['keystrokes'].append(df)
                
                for file in expressions_files:
                    df = pd.read_csv(file)
                    df['participant_id'] = participant_id
                    participant_data['expressions'].append(df)
                
                for file in session_files:
                    with open(file, 'r') as f:
                        session_data = json.load(f)
                        session_data['participant_id'] = participant_id
                        participant_data['sessions'].append(session_data)
                
                self.participants_data[participant_id] = participant_data
                
            except Exception as e:
                print(f"Error loading participant {participant_id}: {e}")
        
        print(f"Loaded data for {len(self.participants_data)} participants")
    
    def analyze_technical_fatigue_indicators(self):
        """Analyze fatigue through performance degradation"""
        print("\n=== Technical Fatigue Analysis ===")
        
        fatigue_results = {}
        
        for participant_id, data in self.participants_data.items():
            if not data['keystrokes']:
                continue
                
            # Combine all keystroke data for this participant
            all_keystrokes = pd.concat(data['keystrokes'], ignore_index=True)
            
            # Sort by timestamp to get temporal progression
            all_keystrokes = all_keystrokes.sort_values('timestamp')
            
            # Calculate fatigue indicators
            fatigue_indicators = self._calculate_fatigue_progression(all_keystrokes)
            fatigue_results[participant_id] = fatigue_indicators
        
        # Aggregate results
        aggregate_fatigue = self._aggregate_fatigue_results(fatigue_results)
        
        print("Fatigue Indicators Summary:")
        print(f"Mean latency increase: {aggregate_fatigue['mean_latency_increase']:.2f}ms")
        print(f"Mean accuracy degradation: {aggregate_fatigue['mean_accuracy_degradation']:.2f}%")
        print(f"Participants showing fatigue: {aggregate_fatigue['participants_with_fatigue']}/{len(fatigue_results)}")
        
        return fatigue_results, aggregate_fatigue
    
    def _calculate_fatigue_progression(self, keystrokes_df):
        """Calculate fatigue indicators for a single participant"""
        if len(keystrokes_df) < 20:
            return {'insufficient_data': True}
        
        # Split session into early and late periods
        n_keystrokes = len(keystrokes_df)
        early_period = keystrokes_df.iloc[:n_keystrokes//3]  # First third
        late_period = keystrokes_df.iloc[-n_keystrokes//3:]  # Last third
        
        # Calculate metrics for each period
        early_latency = early_period['latency_ms'].mean()
        late_latency = late_period['latency_ms'].mean()
        
        early_accuracy = early_period['accuracy'].mean()
        late_accuracy = late_period['accuracy'].mean()
        
        # Count errors (backspace/delete keys)
        early_errors = len(early_period[early_period['key'].isin(['backspace', 'delete'])])
        late_errors = len(late_period[late_period['key'].isin(['backspace', 'delete'])])
        
        early_error_rate = early_errors / len(early_period) * 100
        late_error_rate = late_errors / len(late_period) * 100
        
        # Calculate degradation
        latency_increase = late_latency - early_latency
        accuracy_degradation = (early_accuracy - late_accuracy) * 100
        error_rate_increase = late_error_rate - early_error_rate
        
        # Determine if participant showed significant fatigue
        significant_fatigue = (latency_increase > 10 or  # 10ms increase
                             accuracy_degradation > 5 or  # 5% accuracy drop
                             error_rate_increase > 3)     # 3% more errors
        
        return {
            'latency_increase': latency_increase,
            'accuracy_degradation': accuracy_degradation,
            'error_rate_increase': error_rate_increase,
            'early_latency': early_latency,
            'late_latency': late_latency,
            'early_accuracy': early_accuracy,
            'late_accuracy': late_accuracy,
            'significant_fatigue': significant_fatigue,
            'total_keystrokes': len(keystrokes_df)
        }
    
    def _aggregate_fatigue_results(self, fatigue_results):
        """Aggregate fatigue results across participants"""
        valid_results = {k: v for k, v in fatigue_results.items() 
                        if not v.get('insufficient_data', False)}
        
        if not valid_results:
            return {}
        
        latency_increases = [r['latency_increase'] for r in valid_results.values()]
        accuracy_degradations = [r['accuracy_degradation'] for r in valid_results.values()]
        participants_with_fatigue = sum(r['significant_fatigue'] for r in valid_results.values())
        
        return {
            'mean_latency_increase': np.mean(latency_increases),
            'std_latency_increase': np.std(latency_increases),
            'mean_accuracy_degradation': np.mean(accuracy_degradations),
            'std_accuracy_degradation': np.std(accuracy_degradations),
            'participants_with_fatigue': participants_with_fatigue,
            'total_participants': len(valid_results)
        }
    
    def analyze_cognitive_load_proxies(self):
        """Analyze cognitive load through behavioral proxies"""
        print("\n=== Cognitive Load Proxy Analysis ===")
        
        cognitive_results = {}
        
        for participant_id, data in self.participants_data.items():
            if not data['keystrokes']:
                continue
            
            all_keystrokes = pd.concat(data['keystrokes'], ignore_index=True)
            cognitive_indicators = self._calculate_cognitive_load_proxies(all_keystrokes)
            cognitive_results[participant_id] = cognitive_indicators
        
        # Aggregate results
        aggregate_cognitive = self._aggregate_cognitive_results(cognitive_results)
        
        print("Cognitive Load Indicators:")
        print(f"Mean response variability: {aggregate_cognitive.get('mean_response_variability', 0):.2f}ms")
        print(f"Mean error correction rate: {aggregate_cognitive.get('mean_error_rate', 0):.2f}%")
        print(f"Mean expression switching rate: {aggregate_cognitive.get('mean_switching_rate', 0):.2f}/min")
        
        return cognitive_results, aggregate_cognitive
    
    def _calculate_cognitive_load_proxies(self, keystrokes_df):
        """Calculate cognitive load proxies for a single participant"""
        if len(keystrokes_df) < 10:
            return {'insufficient_data': True}
        
        # Response time variability (higher = more cognitive load)
        latency_variance = keystrokes_df['latency_ms'].var()
        latency_cv = keystrokes_df['latency_ms'].std() / keystrokes_df['latency_ms'].mean()
        
        # Error correction frequency
        error_keys = keystrokes_df[keystrokes_df['key'].isin(['backspace', 'delete'])]
        error_rate = len(error_keys) / len(keystrokes_df) * 100
        
        # Expression switching patterns
        expression_changes = (keystrokes_df['expression'] != keystrokes_df['expression'].shift()).sum()
        session_duration = (keystrokes_df['timestamp'].max() - keystrokes_df['timestamp'].min()) / 60
        switching_rate = expression_changes / session_duration if session_duration > 0 else 0
        
        # Pause patterns (gaps between keystrokes)
        keystroke_intervals = keystrokes_df['timestamp'].diff().dropna()
        long_pauses = (keystroke_intervals > keystroke_intervals.quantile(0.9)).sum()
        pause_rate = long_pauses / len(keystroke_intervals) * 100
        
        return {
            'response_variability': latency_cv,
            'error_rate': error_rate,
            'switching_rate': switching_rate,
            'pause_rate': pause_rate,
            'total_actions': len(keystrokes_df)
        }
    
    def _aggregate_cognitive_results(self, cognitive_results):
        """Aggregate cognitive load results"""
        valid_results = {k: v for k, v in cognitive_results.items() 
                        if not v.get('insufficient_data', False)}
        
        if not valid_results:
            return {}
        
        return {
            'mean_response_variability': np.mean([r['response_variability'] for r in valid_results.values()]),
            'mean_error_rate': np.mean([r['error_rate'] for r in valid_results.values()]),
            'mean_switching_rate': np.mean([r['switching_rate'] for r in valid_results.values()]),
            'mean_pause_rate': np.mean([r['pause_rate'] for r in valid_results.values()])
        }
    
    def analyze_expression_difficulty(self):
        """Analyze which expressions are most difficult/fatiguing"""
        print("\n=== Expression Difficulty Analysis ===")
        
        expression_results = {}
        
        for participant_id, data in self.participants_data.items():
            if not data['keystrokes']:
                continue
            
            all_keystrokes = pd.concat(data['keystrokes'], ignore_index=True)
            
            # Group by expression type
            expression_stats = all_keystrokes.groupby('expression').agg({
                'latency_ms': ['mean', 'std', 'count'],
                'accuracy': ['mean', 'std']
            }).round(3)
            
            expression_results[participant_id] = expression_stats
        
        # Aggregate across participants
        all_expressions = []
        for participant_data in expression_results.values():
            for expr in participant_data.index:
                all_expressions.append({
                    'expression': expr,
                    'mean_latency': participant_data.loc[expr, ('latency_ms', 'mean')],
                    'mean_accuracy': participant_data.loc[expr, ('accuracy', 'mean')],
                    'count': participant_data.loc[expr, ('latency_ms', 'count')]
                })
        
        expressions_df = pd.DataFrame(all_expressions)
        aggregate_expression_stats = expressions_df.groupby('expression').agg({
            'mean_latency': ['mean', 'std'],
            'mean_accuracy': ['mean', 'std'],
            'count': 'sum'
        }).round(3)
        
        # Flatten MultiIndex columns
        aggregate_expression_stats.columns = [
            '_'.join(col).strip() if isinstance(col, tuple) else str(col)
            for col in aggregate_expression_stats.columns.values
        ]
        return aggregate_expression_stats.to_dict()

    def create_performance_visualizations(self):
        """Create visualizations for performance-based evaluation"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Performance-Based Evaluation Results', fontsize=16, fontweight='bold')
        
        # Collect data for visualization
        all_latencies = []
        all_accuracies = []
        all_timestamps = []
        all_participants = []
        
        for participant_id, data in self.participants_data.items():
            if data['keystrokes']:
                df = pd.concat(data['keystrokes'], ignore_index=True)
                all_latencies.extend(df['latency_ms'].tolist())
                all_accuracies.extend(df['accuracy'].tolist())
                all_timestamps.extend(df['timestamp'].tolist())
                all_participants.extend([participant_id] * len(df))
        
        # Plot 1: Latency distribution
        ax1 = axes[0, 0]
        ax1.hist(all_latencies, bins=30, alpha=0.7, color='blue')
        ax1.set_title('Response Latency Distribution')
        ax1.set_xlabel('Latency (ms)')
        ax1.set_ylabel('Frequency')
        ax1.axvline(np.mean(all_latencies), color='red', linestyle='--', 
                   label=f'Mean: {np.mean(all_latencies):.1f}ms')
        ax1.legend()
        
        # Plot 2: Accuracy distribution
        ax2 = axes[0, 1]
        ax2.hist(all_accuracies, bins=20, alpha=0.7, color='green')
        ax2.set_title('Accuracy Distribution')
        ax2.set_xlabel('Accuracy')
        ax2.set_ylabel('Frequency')
        ax2.axvline(np.mean(all_accuracies), color='red', linestyle='--',
                   label=f'Mean: {np.mean(all_accuracies):.2f}')
        ax2.legend()
        
        # Plot 3: Fatigue progression (first participant with sufficient data)
        ax3 = axes[1, 0]
        for participant_id, data in list(self.participants_data.items())[:3]:  # Show first 3 participants
            if data['keystrokes']:
                df = pd.concat(data['keystrokes'], ignore_index=True)
                if len(df) > 20:
                    # Calculate rolling average latency
                    df_sorted = df.sort_values('timestamp')
                    df_sorted['rolling_latency'] = df_sorted['latency_ms'].rolling(window=10).mean()
                    normalized_time = (df_sorted['timestamp'] - df_sorted['timestamp'].min()) / 60  # Minutes
                    ax3.plot(normalized_time, df_sorted['rolling_latency'], 
                            label=f'Participant {participant_id}', alpha=0.7)
        
        ax3.set_title('Latency Progression Over Time')
        ax3.set_xlabel('Session Time (minutes)')
        ax3.set_ylabel('Rolling Average Latency (ms)')
        ax3.legend()
        
        # Plot 4: Expression comparison
        ax4 = axes[1, 1]
        expression_stats = self.analyze_expression_difficulty()
        if expression_stats:
            # Get mean latency per expression
            latency_dict = expression_stats.get('mean_latency_mean', {})
            expressions = list(latency_dict.keys())
            latencies = list(latency_dict.values())
            
            bars = ax4.bar(expressions, latencies)
            ax4.set_title('Mean Latency by Expression Type')
            ax4.set_xlabel('Expression')
            ax4.set_ylabel('Mean Latency (ms)')
            ax4.tick_params(axis='x', rotation=45)
            
            # Add value labels on bars
            for bar, latency in zip(bars, latencies):
                ax4.text(bar.get_x() + bar.get_width()/2., bar.get_height(),
                        f'{latency:.1f}', ha='center', va='bottom')
        
        plt.tight_layout()
        plt.savefig('performance_evaluation_results.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        return fig
    
    def generate_evaluation_report(self):
        """Generate comprehensive evaluation report"""
        print("\n" + "="*60)
        print("PERFORMANCE-BASED EVALUATION REPORT")
        print("="*60)
        
        # Run all analyses
        fatigue_results, aggregate_fatigue = self.analyze_technical_fatigue_indicators()
        cognitive_results, aggregate_cognitive = self.analyze_cognitive_load_proxies()
        expression_stats = self.analyze_expression_difficulty()
        
        # Create report
        report = {
            'study_summary': {
                'total_participants': len(self.participants_data),
                'analysis_type': 'Performance-based evaluation'
            },
            'fatigue_analysis': {
                'technical_indicators': aggregate_fatigue,
                'individual_results': fatigue_results
            },
            'cognitive_load_analysis': {
                'proxy_indicators': aggregate_cognitive,
                'individual_results': cognitive_results
            },
            'expression_analysis': expression_stats if expression_stats else {},
            'key_findings': self._generate_key_findings(aggregate_fatigue, aggregate_cognitive)
        }
        
        # Save report
        with open('performance_evaluation_report.json', 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print("Report saved to: performance_evaluation_report.json")
        return report
    
    def _generate_key_findings(self, fatigue_data, cognitive_data):
        """Generate key findings for dissertation"""
        findings = []
        
        if fatigue_data:
            findings.append(f"Mean response latency increased by {fatigue_data['mean_latency_increase']:.1f}ms during sessions")
            findings.append(f"Mean accuracy degradation of {fatigue_data['mean_accuracy_degradation']:.1f}% observed")
            findings.append(f"{fatigue_data['participants_with_fatigue']}/{fatigue_data['total_participants']} participants showed significant fatigue")
        
        if cognitive_data:
            findings.append(f"Error correction rate averaged {cognitive_data['mean_error_rate']:.1f}%")
            findings.append(f"Response variability coefficient: {cognitive_data['mean_response_variability']:.2f}")
        
        return findings

# Simple post-session questionnaire implementation
class SimplePostSessionQuestionnaire:
    """Simple questionnaire for subjective measures"""
    
    def __init__(self):
        self.questions = {
            'fatigue': "How tired did you feel after this session? (1=Not tired at all, 10=Extremely tired)",
            'difficulty': "How difficult was it to control your facial expressions? (1=Very easy, 10=Very difficult)",
            'comfort': "How comfortable was the typing experience? (1=Very uncomfortable, 10=Very comfortable)",
            'would.use': "Would you use this system for daily tasks? (1=Definitely not, 5=Maybe, 10=Definitely yes)",
            'most_difficult': "Which expression was most difficult to use? (smile/eyebrow/wink_left/wink_right/lip_bite/pucker)",
            'suggestions': "Any suggestions for improvement? (open text)"
        }
    
    def generate_questionnaire_email(self, participant_id: str):
        """Generate email text for questionnaire"""
        email_text = f"""
Subject: Quick Follow-up Survey - Facial Expression Typing Study

Dear Participant {participant_id},

Thank you for participating in our facial expression typing study. We would appreciate your feedback on the experience.

Please respond with your answers to these quick questions:

1. {self.questions['fatigue']}
   Your answer: ___

2. {self.questions['difficulty']}
   Your answer: ___

3. {self.questions['comfort']}
   Your answer: ___

4. {self.questions['would.use']}
   Your answer: ___

5. {self.questions['most_difficult']}
   Your answer: ___

6. {self.questions['suggestions']}
   Your answer: ___

Thank you for your time!

Best regards,
Research Team
"""
        return email_text
    
    def analyze_questionnaire_responses(self, responses_file: str):
        """Analyze questionnaire responses from CSV file"""
        # Assuming responses are collected in CSV format
        try:
            df = pd.read_csv(responses_file)
            
            analysis = {
                'response_count': len(df),
                'mean_fatigue': df['fatigue'].mean(),
                'mean_difficulty': df['difficulty'].mean(),
                'mean_comfort': df['comfort'].mean(),
                'mean_would_use': df['would.use'].mean(),
                'most_difficult_expression': df['most_difficult'].mode().iloc[0] if len(df) > 0 else None,
                'common_suggestions': df['suggestions'].value_counts().head(3).to_dict()
            }
            
            return analysis
        except FileNotFoundError:
            print(f"Questionnaire responses file {responses_file} not found")
            return {}

# Usage example
if __name__ == "__main__":
    # Initialize evaluator
    evaluator = PerformanceBasedEvaluator("study_data")
    
    # Load data
    evaluator.load_participant_data()
    
    # Generate comprehensive report
    report = evaluator.generate_evaluation_report()
    
    # Create visualizations
    evaluator.create_performance_visualizations()
    
    # Generate questionnaire for participants
    questionnaire = SimplePostSessionQuestionnaire()
    
    # Generate questionnaire emails for each participant
    for participant_id in evaluator.participants_data.keys():
        email_text = questionnaire.generate_questionnaire_email(participant_id)
        
        # Save email to file
        with open(f'questionnaire_email_{participant_id}.txt', 'w') as f:
            f.write(email_text)
    
    print("\nEvaluation complete!")
    print("Generated files:")
    print("- performance_evaluation_report.json")
    print("- performance_evaluation_results.png")
    print("- questionnaire_email_[participant_id].txt files")