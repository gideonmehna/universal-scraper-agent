"""
Metrics tracking module.

This module logs all successes and failures with context,
tracks performance metrics, and provides summary statistics.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from collections import defaultdict, deque


class MetricsTracker:
    """
    Tracks metrics for scraping operations.
    
    Logs:
    - All successes with details
    - All failures with error and context
    - Performance metrics
    - Summary statistics
    
    Attributes:
        successes (List[Dict]): List of success records
        failures (List[Dict]): List of failure records
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self) -> None:
        """Initialize Metrics Tracker."""
        self.successes: List[Dict[str, Any]] = []
        self.failures: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(__name__)
    
    def log_success(
        self,
        step: int,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a successful operation.
        
        Args:
            step: Step number
            details: Additional details about the success
        """
        success_record = {
            'step': step,
            'timestamp': datetime.now(),
            'details': details or {}
        }
        
        self.successes.append(success_record)
        
        self.logger.info(
            f"Step {step} succeeded: {details.get('action', 'Unknown')}"
        )
    
    def log_failure(
        self,
        step: int,
        error: str,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a failed operation.
        
        Args:
            step: Step number
            error: Error message
            context: Additional context about the failure
        """
        failure_record = {
            'step': step,
            'timestamp': datetime.now(),
            'error': error,
            'context': context or {}
        }
        
        self.failures.append(failure_record)
        
        self.logger.error(
            f"Step {step} failed: {error}",
            extra={'context': context}
        )
    
    def get_recent_failures(self, n: int = 10) -> List[Dict[str, Any]]:
        """
        Get the most recent failures.
        
        Args:
            n: Number of recent failures to return
            
        Returns:
            List of failure records
        """
        return self.failures[-n:]
    
    def get_failure_patterns(self) -> Dict[str, int]:
        """
        Analyze failure patterns.
        
        Returns:
            Dictionary mapping error types to counts
        """
        error_counts = defaultdict(int)
        
        for failure in self.failures:
            error = failure.get('error', 'Unknown')
            # Extract error type (first part before colon or first word)
            error_type = error.split(':')[0].split()[0] if error else 'Unknown'
            error_counts[error_type] += 1
        
        return dict(error_counts)
    
    def print_summary(self) -> None:
        """Print a summary of all metrics."""
        total_operations = len(self.successes) + len(self.failures)
        success_rate = (
            len(self.successes) / total_operations * 100
            if total_operations > 0 else 0
        )
        
        print("\n" + "="*60)
        print("METRICS SUMMARY")
        print("="*60)
        print(f"Total Operations: {total_operations}")
        print(f"Successes: {len(self.successes)} ({success_rate:.1f}%)")
        print(f"Failures: {len(self.failures)} ({100-success_rate:.1f}%)")
        
        if self.failures:
            print("\nFailure Patterns:")
            patterns = self.get_failure_patterns()
            for error_type, count in sorted(
                patterns.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]:
                print(f"  {error_type}: {count}")
        
        print("="*60 + "\n")
        
        self.logger.info(
            f"Summary: {len(self.successes)} successes, "
            f"{len(self.failures)} failures "
            f"({success_rate:.1f}% success rate)"
        )
    
    def get_summary_dict(self) -> Dict[str, Any]:
        """
        Get summary as a dictionary.
        
        Returns:
            Dictionary with summary statistics
        """
        total_operations = len(self.successes) + len(self.failures)
        success_rate = (
            len(self.successes) / total_operations
            if total_operations > 0 else 0
        )
        
        return {
            'total_operations': total_operations,
            'successes': len(self.successes),
            'failures': len(self.failures),
            'success_rate': success_rate,
            'failure_patterns': self.get_failure_patterns()
        }

