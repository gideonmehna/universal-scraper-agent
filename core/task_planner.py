"""
Task planning module for creating and optimizing execution plans.

This module contains the TaskPlanner class that reads configuration files,
breaks down tasks into execution steps, and optimizes the order of operations.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta


class TaskPlanner:
    """
    Creates and optimizes execution plans from configuration.
    
    Reads scraping configuration and breaks it down into executable
    steps, optimizing the order for efficiency.
    
    Attributes:
        config (Dict): Project configuration dictionary
        settings (Dict): Global settings dictionary
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, config: Dict[str, Any], settings: Dict[str, Any]) -> None:
        """
        Initialize the Task Planner.
        
        Args:
            config: Project configuration dictionary
            settings: Global settings dictionary
        """
        self.config = config
        self.settings = settings
        self.logger = logging.getLogger(__name__)
    
    def create_plan(self) -> List[Dict[str, Any]]:
        """
        Create an execution plan from the configuration.
        
        Reads the scraping configuration and converts it into a list
        of executable steps with all necessary parameters.
        
        Returns:
            List of step dictionaries, each with:
            - action: Step action type
            - parameters: Step-specific parameters
            - dependencies: Steps that must complete first
            - estimated_time: Estimated time in seconds
        """
        plan: List[Dict[str, Any]] = []
        scraping_config = self.config.get('scraping', {})
        
        # Get search strategy
        strategy = scraping_config.get('strategy', {})
        
        # Step 1: Google Search (if configured)
        if strategy.get('google_search', {}).get('enabled', False):
            search_config = strategy['google_search']
            keywords = search_config.get('keywords', [])
            
            # Generate expanded search terms if LLM is available
            if search_config.get('expand_keywords', False):
                # This will be handled by the agent with LLM brain
                pass
            
            plan.append({
                'action': 'google_search',
                'keywords': keywords,
                'max_results': search_config.get('max_results', 10),
                'dependencies': [],
                'estimated_time': len(keywords) * 5  # 5 seconds per keyword
            })
        
        # Step 2: Google Maps (if configured)
        if strategy.get('google_maps', {}).get('enabled', False):
            maps_config = strategy['google_maps']
            plan.append({
                'action': 'google_maps',
                'query': maps_config.get('query', ''),
                'location': maps_config.get('location', ''),
                'max_results': maps_config.get('max_results', 10),
                'dependencies': [],
                'estimated_time': 30
            })
        
        # Step 3: Visit websites from search results
        if scraping_config.get('enrichment', {}).get('visit_websites', False):
            # This step depends on search results
            plan.append({
                'action': 'visit_website',
                'urls': [],  # Will be populated from previous steps
                'extract_contacts': scraping_config.get(
                    'enrichment', {}
                ).get('extract_contacts', True),
                'dependencies': ['google_search', 'google_maps'],
                'estimated_time': 0  # Will be calculated based on URLs
            })
        
        # Step 4: Find emails (if configured)
        if scraping_config.get('enrichment', {}).get('find_emails', False):
            plan.append({
                'action': 'find_emails',
                'domains': [],  # Will be populated from previous steps
                'dependencies': ['visit_website'],
                'estimated_time': 0  # Will be calculated based on domains
            })
        
        # Step 5: Scrape specific URLs (if configured)
        specific_urls = scraping_config.get('urls', [])
        if specific_urls:
            for url_config in specific_urls:
                plan.append({
                    'action': 'scrape_url',
                    'url': url_config.get('url', ''),
                    'selectors': url_config.get('selectors', {}),
                    'dependencies': [],
                    'estimated_time': 10
                })
        
        # Optimize plan
        optimized_plan = self.optimize_plan(plan)
        
        self.logger.info(
            f"Created execution plan with {len(optimized_plan)} steps"
        )
        
        return optimized_plan
    
    def optimize_plan(self, plan: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Optimize the execution plan for efficiency.
        
        Reorders steps to:
        - Execute independent steps in parallel (marked for future)
        - Respect dependencies
        - Group similar operations
        - Minimize total execution time
        
        Args:
            plan: Original execution plan
            
        Returns:
            Optimized execution plan
        """
        if not plan:
            return plan
        
        # Sort by dependencies (steps with no dependencies first)
        def get_dependency_count(step: Dict[str, Any]) -> int:
            return len(step.get('dependencies', []))
        
        optimized = sorted(plan, key=get_dependency_count)
        
        # Update estimated times based on dependencies
        for step in optimized:
            deps = step.get('dependencies', [])
            if deps:
                # Add time from dependencies
                dep_time = sum(
                    s.get('estimated_time', 0)
                    for s in optimized
                    if s.get('action') in deps
                )
                step['estimated_time'] += dep_time
        
        return optimized
    
    def estimate_time(self, plan: List[Dict[str, Any]]) -> int:
        """
        Estimate total execution time for the plan.
        
        Args:
            plan: Execution plan
            
        Returns:
            Estimated time in seconds
        """
        if not plan:
            return 0
        
        # Sum all estimated times (assuming sequential execution)
        total_time = sum(step.get('estimated_time', 0) for step in plan)
        
        # Add buffer for overhead
        total_time = int(total_time * 1.2)  # 20% buffer
        
        return total_time
    
    def get_plan_summary(self, plan: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get a summary of the execution plan.
        
        Args:
            plan: Execution plan
            
        Returns:
            Summary dictionary with:
            - total_steps: Number of steps
            - estimated_time: Total estimated time
            - actions: List of unique actions
        """
        actions = [step.get('action') for step in plan]
        
        return {
            'total_steps': len(plan),
            'estimated_time': self.estimate_time(plan),
            'actions': list(set(actions)),
            'estimated_completion': (
                datetime.now() + timedelta(seconds=self.estimate_time(plan))
            ).isoformat()
        }

