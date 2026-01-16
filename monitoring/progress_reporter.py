"""
Progress reporting module.

This module displays real-time progress information including
current action, records collected, and ETA.
"""

import logging
import sys
from typing import Optional
from datetime import datetime, timedelta


class ProgressReporter:
    """
    Reports progress in real-time.
    
    Displays:
    - Current step and total steps
    - Current action
    - Records collected
    - ETA
    
    Attributes:
        start_time (Optional[datetime]): Start time of process
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self) -> None:
        """Initialize Progress Reporter."""
        self.start_time: Optional[datetime] = None
        self.logger = logging.getLogger(__name__)
    
    def report(
        self,
        current: int,
        total: int,
        action: str,
        records: int = 0
    ) -> None:
        """
        Report current progress.
        
        Args:
            current: Current step number
            total: Total number of steps
            action: Current action being performed
            records: Number of records collected so far
        """
        if self.start_time is None:
            self.start_time = datetime.now()
        
        # Calculate progress percentage
        progress_pct = (current / total * 100) if total > 0 else 0
        
        # Calculate ETA
        elapsed = (datetime.now() - self.start_time).total_seconds()
        if current > 0 and elapsed > 0:
            steps_per_second = current / elapsed
            remaining_steps = total - current
            eta_seconds = remaining_steps / steps_per_second if steps_per_second > 0 else 0
            eta = timedelta(seconds=int(eta_seconds))
            eta_str = str(eta).split('.')[0]  # Remove microseconds
        else:
            eta_str = "Calculating..."
        
        # Create progress bar
        bar_length = 30
        filled = int(bar_length * current / total) if total > 0 else 0
        bar = '█' * filled + '░' * (bar_length - filled)
        
        # Format message
        message = (
            f"\r[{bar}] {progress_pct:.1f}% | "
            f"Step {current}/{total} | "
            f"Action: {action} | "
            f"Records: {records} | "
            f"ETA: {eta_str}"
        )
        
        # Print to console
        sys.stdout.write(message)
        sys.stdout.flush()
        
        # Log to file
        self.logger.info(
            f"Progress: {current}/{total} ({progress_pct:.1f}%) - "
            f"{action} - {records} records - ETA: {eta_str}"
        )
    
    def finish(self) -> None:
        """Mark progress reporting as finished."""
        if self.start_time:
            elapsed = datetime.now() - self.start_time
            print(f"\n\nCompleted in {elapsed}")
            self.logger.info(f"Process completed in {elapsed}")

