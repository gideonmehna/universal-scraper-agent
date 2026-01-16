"""
Health monitoring module.

This module tracks the health of the scraping process, including
progress, success rates, and data quality metrics.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import deque


class HealthMonitor:
    """
    Monitors the health of the scraping process.
    
    Tracks:
    - Expected vs actual progress
    - Success rate
    - Time remaining
    - Data quality
    
    Attributes:
        expected_steps (int): Expected number of steps
        checkpoints (deque): Recent checkpoint history
        start_time (datetime): Process start time
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, expected_steps: int = 10) -> None:
        """
        Initialize Health Monitor.
        
        Args:
            expected_steps: Expected number of execution steps
        """
        self.expected_steps = expected_steps
        self.checkpoints: deque = deque(maxlen=100)
        self.start_time = datetime.now()
        self.logger = logging.getLogger(__name__)
    
    def checkpoint(
        self,
        step: int,
        success: bool,
        data: Optional[Any] = None
    ) -> None:
        """
        Record a checkpoint.
        
        Args:
            step: Step number
            success: Whether step succeeded
            data: Data collected (optional)
        """
        checkpoint = {
            'step': step,
            'success': success,
            'timestamp': datetime.now(),
            'data_size': len(data) if isinstance(data, list) else (
                1 if data else 0
            )
        }
        
        self.checkpoints.append(checkpoint)
        
        self.logger.debug(
            f"Checkpoint {step}: {'SUCCESS' if success else 'FAILURE'}"
        )
    
    def should_continue(self) -> bool:
        """
        Determine if scraping should continue.
        
        Checks:
        - Success rate (stop if too low)
        - Progress rate (stop if too slow)
        - Recent failures (stop if too many)
        
        Returns:
            True if should continue, False otherwise
        """
        if not self.checkpoints:
            return True
        
        # Calculate success rate
        recent_checkpoints = list(self.checkpoints)[-10:]
        if recent_checkpoints:
            success_count = sum(1 for cp in recent_checkpoints if cp['success'])
            success_rate = success_count / len(recent_checkpoints)
            
            # Stop if success rate is too low
            if success_rate < 0.3:  # Less than 30% success
                self.logger.warning(
                    f"Success rate too low: {success_rate:.2%}. "
                    "Stopping execution."
                )
                return False
        
        # Check if we're making progress
        current_step = max(cp['step'] for cp in self.checkpoints) if self.checkpoints else 0
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if elapsed > 0:
            steps_per_second = current_step / elapsed
            estimated_total_time = self.expected_steps / steps_per_second if steps_per_second > 0 else float('inf')
            
            # Stop if estimated time is too long (more than 2 hours)
            if estimated_total_time > 7200:
                self.logger.warning(
                    f"Estimated completion time too long: "
                    f"{estimated_total_time/60:.1f} minutes. Stopping."
                )
                return False
        
        return True
    
    def get_status_message(self) -> str:
        """
        Get a status message about current health.
        
        Returns:
            Status message string
        """
        if not self.checkpoints:
            return "No checkpoints recorded yet."
        
        current_step = max(cp['step'] for cp in self.checkpoints)
        success_count = sum(1 for cp in self.checkpoints if cp['success'])
        failure_count = len(self.checkpoints) - success_count
        
        elapsed = (datetime.now() - self.start_time).total_seconds()
        success_rate = success_count / len(self.checkpoints) if self.checkpoints else 0
        
        # Calculate ETA
        if current_step > 0 and elapsed > 0:
            steps_per_second = current_step / elapsed
            remaining_steps = max(0, self.expected_steps - current_step)
            eta_seconds = remaining_steps / steps_per_second if steps_per_second > 0 else 0
            eta_str = f"{eta_seconds/60:.1f} minutes" if eta_seconds < 3600 else f"{eta_seconds/3600:.1f} hours"
        else:
            eta_str = "Unknown"
        
        return (
            f"Step {current_step}/{self.expected_steps} | "
            f"Success: {success_count} | Failures: {failure_count} | "
            f"Success Rate: {success_rate:.1%} | ETA: {eta_str}"
        )
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get current health metrics.
        
        Returns:
            Dictionary with health metrics
        """
        if not self.checkpoints:
            return {
                'total_checkpoints': 0,
                'success_count': 0,
                'failure_count': 0,
                'success_rate': 0.0,
                'current_step': 0,
                'expected_steps': self.expected_steps,
                'elapsed_seconds': 0,
                'eta_seconds': None
            }
        
        current_step = max(cp['step'] for cp in self.checkpoints)
        success_count = sum(1 for cp in self.checkpoints if cp['success'])
        failure_count = len(self.checkpoints) - success_count
        success_rate = success_count / len(self.checkpoints)
        
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        # Calculate ETA
        if current_step > 0 and elapsed > 0:
            steps_per_second = current_step / elapsed
            remaining_steps = max(0, self.expected_steps - current_step)
            eta_seconds = remaining_steps / steps_per_second if steps_per_second > 0 else None
        else:
            eta_seconds = None
        
        return {
            'total_checkpoints': len(self.checkpoints),
            'success_count': success_count,
            'failure_count': failure_count,
            'success_rate': success_rate,
            'current_step': current_step,
            'expected_steps': self.expected_steps,
            'elapsed_seconds': elapsed,
            'eta_seconds': eta_seconds,
            'progress_percent': (
                current_step / self.expected_steps * 100
                if self.expected_steps > 0 else 0
            )
        }

