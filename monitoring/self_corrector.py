"""
Self-correction module.

This module analyzes errors and suggests corrections to the
configuration or execution strategy.
"""

import logging
from typing import Dict, List, Optional, Any
from monitoring.metrics_tracker import MetricsTracker


class SelfCorrector:
    """
    Analyzes errors and suggests corrections.
    
    Analyzes:
    - Recent error patterns
    - Failure causes
    - Configuration issues
    
    Suggests:
    - Config changes
    - Retry strategies
    - Rate limit adjustments
    
    Attributes:
        metrics_tracker (MetricsTracker): Metrics tracker instance
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, metrics_tracker: MetricsTracker) -> None:
        """
        Initialize Self Corrector.
        
        Args:
            metrics_tracker: Metrics tracker instance
        """
        self.metrics_tracker = metrics_tracker
        self.logger = logging.getLogger(__name__)
    
    def analyze_and_fix(
        self,
        errors: List[str],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze errors and suggest fixes.
        
        Args:
            errors: List of error messages
            config: Current configuration
            
        Returns:
            Dictionary with:
            - should_retry: Whether to retry the operation
            - suggested_changes: Suggested config changes
            - reason: Reason for the suggestion
        """
        if not errors:
            return {
                'should_retry': False,
                'suggested_changes': {},
                'reason': 'No errors to analyze'
            }
        
        # Analyze error patterns
        error_text = ' '.join(errors).lower()
        
        # Check for rate limiting errors
        if any(keyword in error_text for keyword in [
            'rate limit', '429', 'too many requests', 'quota'
        ]):
            return {
                'should_retry': True,
                'suggested_changes': {
                    'rate_limit': config.get('performance', {}).get(
                        'default_rate_limit', 20
                    ) * 0.5  # Reduce by half
                },
                'reason': 'Rate limiting detected. Reducing rate limit.'
            }
        
        # Check for timeout errors
        if any(keyword in error_text for keyword in [
            'timeout', 'timed out', 'connection'
        ]):
            return {
                'should_retry': True,
                'suggested_changes': {
                    'timeout': config.get('performance', {}).get(
                        'default_timeout', 30
                    ) * 1.5  # Increase by 50%
                },
                'reason': 'Timeout detected. Increasing timeout.'
            }
        
        # Check for authentication errors
        if any(keyword in error_text for keyword in [
            'unauthorized', '401', 'authentication', 'api key'
        ]):
            return {
                'should_retry': False,
                'suggested_changes': {},
                'reason': 'Authentication error. Check API keys.'
            }
        
        # Check for not found errors
        if any(keyword in error_text for keyword in [
            '404', 'not found', 'does not exist'
        ]):
            return {
                'should_retry': False,
                'suggested_changes': {},
                'reason': 'Resource not found. Skipping.'
            }
        
        # Check recent failure rate
        recent_failures = self.metrics_tracker.get_recent_failures(10)
        if len(recent_failures) >= 7:  # 70% failure rate
            return {
                'should_retry': False,
                'suggested_changes': {},
                'reason': 'High failure rate. Stopping to prevent waste.'
            }
        
        # Default: retry once
        return {
            'should_retry': True,
            'suggested_changes': {},
            'reason': 'Retrying after error.'
        }
    
    def get_recommendations(
        self,
        config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Get recommendations based on metrics.
        
        Args:
            config: Current configuration
            
        Returns:
            List of recommendation dictionaries
        """
        recommendations = []
        
        # Analyze failure patterns
        patterns = self.metrics_tracker.get_failure_patterns()
        
        # Check if rate limiting is a common issue
        if any('rate' in pattern.lower() or '429' in pattern
               for pattern in patterns.keys()):
            recommendations.append({
                'type': 'rate_limit',
                'message': 'Consider reducing rate limits',
                'suggestion': 'Reduce default_rate_limit by 25%'
            })
        
        # Check success rate
        summary = self.metrics_tracker.get_summary_dict()
        if summary['success_rate'] < 0.5:
            recommendations.append({
                'type': 'low_success_rate',
                'message': 'Success rate is below 50%',
                'suggestion': 'Review error patterns and adjust strategy'
            })
        
        return recommendations

