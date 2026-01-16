"""
Main orchestrator for the Universal Scraper Agent.

This module contains the UniversalScraperAgent class that coordinates
all scraping operations, data processing, monitoring, and export.
"""

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml

from core.llm_brain import LLMBrain
from core.task_planner import TaskPlanner
from core.data_cleaner import DataCleaner
from monitoring.health_monitor import HealthMonitor
from monitoring.metrics_tracker import MetricsTracker
from monitoring.progress_reporter import ProgressReporter
from monitoring.self_corrector import SelfCorrector
from outputs.google_sheets_exporter import GoogleSheetsExporter
from outputs.csv_exporter import CSVExporter


class UniversalScraperAgent:
    """
    Main orchestrator for the Universal Scraper Agent.
    
    Coordinates all components to execute scraping tasks based on
    YAML configuration files. Handles initialization, execution,
    error recovery, and data export.
    
    Attributes:
        config_path (str): Path to the project configuration YAML file
        config (Dict): Loaded configuration dictionary
        settings (Dict): Global settings from config/settings.yaml
        llm_brain (LLMBrain): LLM integration for intelligent analysis
        task_planner (TaskPlanner): Creates and optimizes execution plans
        data_cleaner (DataCleaner): Validates and cleans scraped data
        health_monitor (HealthMonitor): Tracks system health
        metrics_tracker (MetricsTracker): Logs successes and failures
        progress_reporter (ProgressReporter): Displays real-time progress
        self_corrector (SelfCorrector): Analyzes and fixes errors
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, config_path: str) -> None:
        """
        Initialize the Universal Scraper Agent.
        
        Args:
            config_path: Path to the project configuration YAML file
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid YAML
            ValueError: If required config sections are missing
        """
        self.config_path = config_path
        self.config: Dict[str, Any] = {}
        self.settings: Dict[str, Any] = {}
        self.logger = self._setup_logging()
        
        try:
            # Load project config
            self._load_config()
            
            # Load global settings
            self._load_settings()
            
            # Initialize components
            self._initialize_components()
            
            self.logger.info(
                f"Universal Scraper Agent initialized with config: {config_path}"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to initialize agent: {e}", exc_info=True)
            raise
    
    def _setup_logging(self) -> logging.Logger:
        """
        Set up logging configuration.
        
        Returns:
            Configured logger instance
        """
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        # Avoid duplicate handlers
        if not logger.handlers:
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # File handler (will be configured after settings load)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        return logger
    
    def _load_config(self) -> None:
        """
        Load project configuration from YAML file.
        
        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid
            ValueError: If required sections are missing
        """
        config_file = Path(self.config_path)
        
        if not config_file.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise yaml.YAMLError(
                f"Invalid YAML in config file: {e}"
            ) from e
        
        # Validate required sections
        required_sections = ['project', 'scraping']
        for section in required_sections:
            if section not in self.config:
                raise ValueError(
                    f"Missing required config section: {section}"
                )
    
    def _load_settings(self) -> None:
        """
        Load global settings from config/settings.yaml.
        
        Creates default settings if file doesn't exist.
        """
        settings_path = Path('config/settings.yaml')
        
        if settings_path.exists():
            try:
                with open(settings_path, 'r', encoding='utf-8') as f:
                    self.settings = yaml.safe_load(f) or {}
            except yaml.YAMLError as e:
                self.logger.warning(
                    f"Failed to load settings.yaml: {e}. Using defaults."
                )
                self.settings = {}
        else:
            self.logger.info("settings.yaml not found. Using defaults.")
            self.settings = {}
        
        # Set defaults
        self.settings.setdefault('logging', {}).setdefault('level', 'INFO')
        self.settings.setdefault('logging', {}).setdefault(
            'directory', 'logs/'
        )
        self.settings.setdefault('performance', {}).setdefault(
            'default_timeout', 30
        )
        self.settings.setdefault('performance', {}).setdefault(
            'default_rate_limit', 20
        )
        self.settings.setdefault('performance', {}).setdefault(
            'cache_enabled', True
        )
        
        # Setup file logging
        log_dir = Path(self.settings['logging']['directory'])
        log_dir.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(
            log_dir / 'scraper_agent.log'
        )
        file_handler.setLevel(
            getattr(logging, self.settings['logging']['level'])
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
    
    def _initialize_components(self) -> None:
        """
        Initialize all agent components.
        
        Raises:
            Exception: If component initialization fails
        """
        try:
            # Initialize LLM brain
            llm_config = self.config.get('llm', {})
            self.llm_brain = LLMBrain(
                provider=llm_config.get('provider', 'gemini'),
                api_key=llm_config.get('api_key'),
                model=llm_config.get('model')
            )
            
            # Initialize task planner
            self.task_planner = TaskPlanner(
                config=self.config,
                settings=self.settings
            )
            
            # Initialize data cleaner
            self.data_cleaner = DataCleaner(
                schema=self.config.get('data_schema', {}),
                quality_requirements=self.config.get('quality', {})
            )
            
            # Initialize monitoring components
            self.health_monitor = HealthMonitor(
                expected_steps=self.config.get('scraping', {}).get(
                    'expected_steps', 10
                )
            )
            
            self.metrics_tracker = MetricsTracker()
            
            self.progress_reporter = ProgressReporter()
            
            self.self_corrector = SelfCorrector(
                metrics_tracker=self.metrics_tracker
            )
            
            # Initialize exporters
            export_config = self.config.get('export', {})
            
            if export_config.get('google_sheets', {}).get('enabled', False):
                self.google_sheets_exporter = GoogleSheetsExporter(
                    credentials_path=export_config.get(
                        'google_sheets', {}
                    ).get('credentials_path')
                )
            else:
                self.google_sheets_exporter = None
            
            self.csv_exporter = CSVExporter(
                output_dir=export_config.get('csv', {}).get(
                    'output_directory', 'output/'
                )
            )
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.logger.error(
                f"Failed to initialize components: {e}", exc_info=True
            )
            raise
    
    def run(self) -> List[Dict[str, Any]]:
        """
        Execute the scraping task from start to finish.
        
        This method:
        1. Creates an execution plan
        2. Executes each step
        3. Monitors health and progress
        4. Handles errors and self-correction
        5. Cleans and validates data
        6. Exports results
        
        Returns:
            List of cleaned and validated data records
            
        Raises:
            Exception: If critical failure occurs
        """
        self.logger.info("Starting scraping execution")
        
        try:
            # Create execution plan
            plan = self.task_planner.create_plan()
            self.logger.info(f"Created execution plan with {len(plan)} steps")
            
            # Initialize data collection
            collected_data: List[Dict[str, Any]] = []
            
            # Execute each step
            for step_idx, step in enumerate(plan, 1):
                try:
                    self.progress_reporter.report(
                        current=step_idx,
                        total=len(plan),
                        action=step.get('action', 'Unknown'),
                        records=len(collected_data)
                    )
                    
                    # Check health before proceeding
                    if not self.health_monitor.should_continue():
                        self.logger.warning(
                            "Health monitor indicates we should stop"
                        )
                        break
                    
                    # Execute step
                    step_data = self._execute_step(step)
                    
                    if step_data:
                        if isinstance(step_data, list):
                            collected_data.extend(step_data)
                        else:
                            collected_data.append(step_data)
                    
                    # Record success
                    self.metrics_tracker.log_success(
                        step=step_idx,
                        details={
                            'action': step.get('action'),
                            'records_collected': len(step_data) if isinstance(
                                step_data, list
                            ) else 1
                        }
                    )
                    
                    # Update health monitor
                    self.health_monitor.checkpoint(
                        step=step_idx,
                        success=True,
                        data=step_data
                    )
                    
                except Exception as e:
                    self.logger.error(
                        f"Error executing step {step_idx}: {e}",
                        exc_info=True
                    )
                    
                    # Record failure
                    self.metrics_tracker.log_failure(
                        step=step_idx,
                        error=str(e),
                        context={
                            'step': step,
                            'collected_so_far': len(collected_data)
                        }
                    )
                    
                    # Update health monitor
                    self.health_monitor.checkpoint(
                        step=step_idx,
                        success=False,
                        data=None
                    )
                    
                    # Attempt self-correction
                    correction = self.self_corrector.analyze_and_fix(
                        errors=[str(e)],
                        config=self.config
                    )
                    
                    if correction.get('should_retry', False):
                        self.logger.info("Retrying step after correction")
                        try:
                            step_data = self._execute_step(step)
                            if step_data:
                                if isinstance(step_data, list):
                                    collected_data.extend(step_data)
                                else:
                                    collected_data.append(step_data)
                        except Exception as retry_error:
                            self.logger.error(
                                f"Retry also failed: {retry_error}"
                            )
                    else:
                        self.logger.warning(
                            f"Skipping step {step_idx} after failure"
                        )
            
            # Clean and validate data
            self.logger.info(
                f"Cleaning and validating {len(collected_data)} records"
            )
            cleaned_data = self.data_cleaner.clean(collected_data)
            
            self.logger.info(
                f"After cleaning: {len(cleaned_data)} valid records"
            )
            
            # Export data
            if cleaned_data:
                self._export_data(cleaned_data)
            
            # Print summary
            self.metrics_tracker.print_summary()
            
            self.logger.info(
                f"Scraping completed. Collected {len(cleaned_data)} records"
            )
            
            return cleaned_data
            
        except Exception as e:
            self.logger.error(
                f"Critical error during execution: {e}", exc_info=True
            )
            raise
    
    def _execute_step(self, step: Dict[str, Any]) -> Optional[Any]:
        """
        Execute a single step from the execution plan.
        
        Args:
            step: Step configuration dictionary with 'action' and parameters
            
        Returns:
            Data collected from this step, or None if no data
            
        Raises:
            ValueError: If step action is unknown
        """
        action = step.get('action')
        
        if not action:
            raise ValueError("Step missing 'action' field")
        
        self.logger.debug(f"Executing step: {action}")
        
        # Import scrapers dynamically to avoid circular imports
        if action == 'google_search':
            from scrapers.google_search_scraper import GoogleSearchScraper
            scraper = GoogleSearchScraper(
                rate_limit=self.settings['performance']['default_rate_limit']
            )
            return scraper.search(
                keywords=step.get('keywords', []),
                max_results=step.get('max_results', 10)
            )
        
        elif action == 'google_maps':
            from scrapers.google_maps_scraper import GoogleMapsScraper
            scraper = GoogleMapsScraper(
                rate_limit=self.settings['performance']['default_rate_limit']
            )
            return scraper.search(
                query=step.get('query', ''),
                location=step.get('location', ''),
                max_results=step.get('max_results', 10)
            )
        
        elif action == 'scrape_url':
            from scrapers.web_scraper import WebScraper
            scraper = WebScraper(
                timeout=self.settings['performance']['default_timeout']
            )
            return scraper.scrape(
                url=step.get('url', ''),
                selectors=step.get('selectors', {})
            )
        
        elif action == 'visit_website':
            from enrichers.website_visitor import WebsiteVisitor
            visitor = WebsiteVisitor(
                llm_brain=self.llm_brain
            )
            # Handle both single URL and list of URLs
            urls = step.get('urls', [])
            if not urls:
                # Fallback to single url field
                url = step.get('url', '')
                if url:
                    urls = [url]
            
            if not urls:
                self.logger.warning("No URLs provided for visit_website step")
                return []
            
            # Visit all URLs and collect results
            results = []
            for url in urls:
                try:
                    result = visitor.visit(
                        url=url,
                        extract_contacts=step.get('extract_contacts', True)
                    )
                    if result:
                        results.append(result)
                except Exception as e:
                    self.logger.error(f"Error visiting {url}: {e}")
                    continue
            
            return results
        
        elif action == 'find_emails':
            from enrichers.email_finder import EmailFinder
            finder = EmailFinder(
                llm_brain=self.llm_brain
            )
            # Handle both single domain and list of domains
            domains = step.get('domains', [])
            if not domains:
                # Fallback to single domain field
                domain = step.get('domain', '')
                if domain:
                    domains = [domain]
            
            if not domains:
                self.logger.warning("No domains provided for find_emails step")
                return []
            
            # Find emails for all domains
            results = []
            for domain in domains:
                try:
                    emails = finder.find_emails(
                        domain=domain,
                        company_name=step.get('company_name', '')
                    )
                    if emails:
                        # Add domain to each email result
                        for email_dict in emails:
                            email_dict['domain'] = domain
                        results.extend(emails)
                except Exception as e:
                    self.logger.error(f"Error finding emails for {domain}: {e}")
                    continue
            
            return results
        
        else:
            raise ValueError(f"Unknown step action: {action}")
    
    def _export_data(self, data: List[Dict[str, Any]]) -> None:
        """
        Export data to configured output formats.
        
        Args:
            data: List of data records to export
        """
        export_config = self.config.get('export', {})
        
        # Export to CSV
        if export_config.get('csv', {}).get('enabled', True):
            try:
                csv_path = self.csv_exporter.export(
                    data=data,
                    filename=self.config.get('project', {}).get(
                        'name', 'scraped_data'
                    )
                )
                self.logger.info(f"Data exported to CSV: {csv_path}")
            except Exception as e:
                self.logger.error(f"Failed to export to CSV: {e}")
        
        # Export to Google Sheets
        if (export_config.get('google_sheets', {}).get('enabled', False) and
                self.google_sheets_exporter):
            try:
                sheet_url = self.google_sheets_exporter.export(
                    data=data,
                    sheet_name=self.config.get('project', {}).get(
                        'name', 'Scraped Data'
                    )
                )
                self.logger.info(f"Data exported to Google Sheets: {sheet_url}")
            except Exception as e:
                self.logger.error(
                    f"Failed to export to Google Sheets: {e}"
                )

