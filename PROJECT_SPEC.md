# Universal Scraper Agent - Development Specification

## PROJECT OVERVIEW
Build a production-ready, autonomous web scraping agent that can collect data from any source based on YAML configuration files.

## TECH STACK
- Python 3.11+
- Gemini/Claude for LLM
- BeautifulSoup4 + Selenium for scraping
- Google Sheets API for export
- PostgreSQL for caching (optional)
- Docker for deployment

## ARCHITECTURE

### Core Modules (`core/`)

#### 1. `agent.py` - Main Orchestrator
```python
class UniversalScraperAgent:
    - __init__(config_path)
    - run() -> List[Dict]
    - _execute_step(step)
    - _export_data(data)
```

Responsibilities:
- Load YAML config
- Initialize all components
- Create execution plan
- Execute scraping steps
- Handle errors and self-correction
- Export results

#### 2. `llm_brain.py` - LLM Integration
```python
class LLMBrain:
    - analyze_website(url) -> Dict
    - extract_contacts(html) -> List[str]
    - generate_search_terms(keywords) -> List[str]
    - understand_page_structure(html) -> Dict
```

Responsibilities:
- Integrate with Gemini API
- Analyze web pages intelligently
- Extract structured data from unstructured HTML
- Adapt to different website layouts

#### 3. `task_planner.py` - Task Planning
```python
class TaskPlanner:
    - create_plan(config) -> List[Dict]
    - optimize_plan(plan) -> List[Dict]
    - estimate_time(plan) -> int
```

Responsibilities:
- Read config file
- Break down into execution steps
- Optimize order of operations
- Estimate completion time

#### 4. `data_cleaner.py` - Data Validation
```python
class DataCleaner:
    - clean(data) -> List[Dict]
    - validate(record) -> bool
    - deduplicate(data) -> List[Dict]
    - normalize(record) -> Dict
```

Responsibilities:
- Remove duplicates
- Validate data quality
- Normalize formats
- Filter incomplete records

### Scraper Modules (`scrapers/`)

#### 1. `google_search_scraper.py`
- Search Google with keywords
- Extract title, URL, description
- Handle pagination
- Respect rate limits

#### 2. `google_maps_scraper.py`
- Search Google Maps/Places
- Extract business info
- Get coordinates
- Handle API limits

#### 3. `web_scraper.py` - Generic Web Scraper
- Visit any URL
- Extract data with BeautifulSoup
- Handle dynamic content (Selenium)
- Follow robots.txt

### Enricher Modules (`enrichers/`)

#### 1. `website_visitor.py`
- Visit website URLs
- Extract contact info
- Find social media links
- Parse structured data

#### 2. `email_finder.py`
- Find emails from domains
- Validate email addresses
- Use Hunter.io API (optional)
- Pattern-based extraction

### Monitoring Modules (`monitoring/`)

#### 1. `health_monitor.py`
```python
class HealthMonitor:
    - checkpoint(step, success, data)
    - should_continue() -> bool
    - get_status_message() -> str
```

Tracks:
- Expected vs actual progress
- Success rate
- Time remaining
- Data quality

#### 2. `metrics_tracker.py`
```python
class MetricsTracker:
    - log_success(step, details)
    - log_failure(step, error, context)
    - get_recent_failures(n) -> List
    - print_summary()
```

Logs:
- All successes
- All failures with context
- Performance metrics
- Summary statistics

#### 3. `progress_reporter.py`
```python
class ProgressReporter:
    - report(current, total, action, records)
```

Displays:
- Real-time progress
- Current action
- Records collected
- ETA

#### 4. `self_corrector.py`
```python
class SelfCorrector:
    - analyze_and_fix(errors, config) -> Dict
```

- Analyzes recent errors
- Suggests corrections
- Updates config automatically
- Recommends when to stop

### Output Modules (`outputs/`)

#### 1. `google_sheets_exporter.py`
- Create/update Google Sheets
- Handle authentication
- Format data
- Share with users

#### 2. `csv_exporter.py`
- Export to CSV
- Handle large datasets
- Add metadata
- Timestamp files

## CONFIGURATION SYSTEM

### Global Settings (`config/settings.yaml`)
```yaml
logging:
  level: INFO
  directory: logs/

performance:
  default_timeout: 30
  default_rate_limit: 20
  cache_enabled: true
```

### Project Configs (`config/projects/*.yaml`)
Each project has its own config file with:
- Search strategy
- Data schema
- Quality requirements
- Output format
- Performance settings
- LLM configuration

## FEATURES

### Self-Monitoring
- Health checks every N steps
- Automatic error detection
- Performance tracking
- Progress estimation

### Self-Correction
- Analyzes failure patterns
- Suggests config changes
- Adapts rate limits
- Retries intelligently

### Error Handling
- Comprehensive try/catch
- Detailed error logging
- Graceful degradation
- Recovery strategies

### Caching
- Cache HTTP responses
- Avoid re-scraping
- Configurable TTL
- Clear cache option

### Rate Limiting
- Per-source rate limits
- Exponential backoff
- Respect robots.txt
- Proxy rotation (optional)

## DEVELOPMENT PHASES

### Phase 1: Core Infrastructure (Week 1)
- [ ] Project structure
- [ ] Main agent class
- [ ] Config loading
- [ ] Basic logging
- [ ] Git repo setup

### Phase 2: Scrapers (Week 2)
- [ ] Google Search scraper
- [ ] Google Maps scraper
- [ ] Generic web scraper
- [ ] Error handling
- [ ] Rate limiting

### Phase 3: Data Processing (Week 3)
- [ ] Data cleaner
- [ ] Validation logic
- [ ] Deduplication
- [ ] Enrichment modules
- [ ] LLM integration

### Phase 4: Monitoring (Week 4)
- [ ] Health monitor
- [ ] Metrics tracker
- [ ] Progress reporter
- [ ] Self-corrector
- [ ] Comprehensive logging

### Phase 5: Outputs (Week 5)
- [ ] CSV exporter
- [ ] Google Sheets exporter
- [ ] Format options
- [ ] Metadata handling

### Phase 6: Testing & Documentation (Week 6)
- [ ] Unit tests
- [ ] Integration tests
- [ ] Documentation
- [ ] Example configs
- [ ] Docker setup

## CODE QUALITY REQUIREMENTS

### Style
- PEP 8 compliant
- Type hints everywhere
- Comprehensive docstrings
- Max line length: 100

### Documentation
- Module docstrings
- Class docstrings
- Method docstrings with Args/Returns
- Inline comments for complex logic

### Testing
- Unit tests for all classes
- Integration tests for workflows
- Mock external APIs
- 80%+ code coverage

### Error Handling
- Never bare except clauses
- Log all exceptions
- Provide context
- User-friendly messages

### Logging
- Use appropriate levels (DEBUG, INFO, WARNING, ERROR)
- Include timestamps
- Log to file and console
- Structured logging

## AUTONOMOUS DEVELOPMENT INSTRUCTIONS

When building this project autonomously:

1. **Start with core/agent.py**
   - Create the main orchestrator
   - Load config
   - Initialize components
   - Basic execution loop

2. **Build scrapers one by one**
   - Start with simplest (google_search)
   - Add error handling
   - Add rate limiting
   - Test with real URLs

3. **Add monitoring progressively**
   - Basic logging first
   - Then health monitoring
   - Then metrics tracking
   - Finally self-correction

4. **Commit frequently**
   - After each module
   - After each feature
   - With clear messages
   - Keep history clean

5. **Test as you go**
   - Write tests alongside code
   - Run tests before committing
   - Fix failures immediately
   - Keep tests passing

6. **Document continuously**
   - Add docstrings while coding
   - Update README
   - Add code comments
   - Create examples

## SUCCESS CRITERIA

The project is complete when:
- [ ] All modules implemented
- [ ] Tests passing
- [ ] Documentation complete
- [ ] Can scrape ReVine Churches successfully
- [ ] Exports to Google Sheets
- [ ] Handles errors gracefully
- [ ] Self-monitors and corrects
- [ ] Docker container works
- [ ] Production-ready code

## EXAMPLE USAGE

```python
from core.agent impXort UniversalScraperAgent

# Create agent with config
agent = UniversalScraperAgent('config/projects/revine_churches.yaml')

# Run scraping
results = agent.run()

# Results automatically exported to Google Sheets
print(f"Collected {len(results)} records")
```

## NEXT STEPS FOR AUTONOMOUS AGENT

1. Read this entire specification
2. Create project structure
3. Implement core/agent.py first
4. Build scrapers
5. Add monitoring
6. Add exports
7. Test everything
8. Document
9. Commit frequently
10. Report progress
