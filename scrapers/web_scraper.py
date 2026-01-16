"""
Generic web scraper module.

This module provides functionality to scrape any website using
BeautifulSoup and Selenium for dynamic content.
"""

import logging
import time
from typing import Dict, List, Optional, Any
import requests
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlparse
import re

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, WebDriverException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False


class WebScraper:
    """
    Generic web scraper for any URL.
    
    Supports:
    - Static content scraping with BeautifulSoup
    - Dynamic content with Selenium
    - Robots.txt compliance
    - CSS selector-based extraction
    
    Attributes:
        timeout (int): Request timeout in seconds
        use_selenium (bool): Whether to use Selenium for dynamic content
        logger (logging.Logger): Logger instance
        session (requests.Session): HTTP session
        robots_parser (Dict[str, RobotFileParser]): Cached robots.txt parsers
    """
    
    def __init__(
        self,
        timeout: int = 30,
        use_selenium: bool = False
    ) -> None:
        """
        Initialize Web Scraper.
        
        Args:
            timeout: Request timeout in seconds
            use_selenium: Whether to use Selenium (requires ChromeDriver)
        """
        self.timeout = timeout
        self.use_selenium = use_selenium and SELENIUM_AVAILABLE
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/91.0.4472.124 Safari/537.36'
            )
        })
        self.robots_parsers: Dict[str, RobotFileParser] = {}
        
        if self.use_selenium:
            self._setup_selenium()
    
    def _setup_selenium(self) -> None:
        """
        Setup Selenium WebDriver.
        
        Raises:
            RuntimeError: If Selenium is not available
        """
        if not SELENIUM_AVAILABLE:
            raise RuntimeError(
                "Selenium not available. Install with: pip install selenium"
            )
        
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument(
                'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36'
            )
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.logger.info("Selenium WebDriver initialized")
        except Exception as e:
            self.logger.warning(
                f"Failed to initialize Selenium: {e}. "
                "Falling back to requests only."
            )
            self.use_selenium = False
    
    def scrape(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Scrape a URL and extract data using CSS selectors.
        
        Args:
            url: URL to scrape
            selectors: Dictionary mapping field names to CSS selectors
                      Example: {'title': 'h1', 'content': '.main-content'}
            
        Returns:
            Dictionary with scraped data
        """
        try:
            # Check robots.txt
            if not self._can_fetch(url):
                self.logger.warning(f"Robots.txt disallows: {url}")
                return {}
            
            # Get page content
            if self.use_selenium:
                html = self._fetch_with_selenium(url)
            else:
                html = self._fetch_with_requests(url)
            
            if not html:
                return {}
            
            # Parse HTML
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract data
            if selectors:
                data = self._extract_with_selectors(soup, selectors)
            else:
                # Extract basic information
                data = self._extract_basic_info(soup)
            
            data['url'] = url
            data['scraped_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
            
            return data
            
        except Exception as e:
            self.logger.error(f"Error scraping {url}: {e}", exc_info=True)
            return {}
    
    def _can_fetch(self, url: str) -> bool:
        """
        Check if URL can be fetched according to robots.txt.
        
        Args:
            url: URL to check
            
        Returns:
            True if allowed, False otherwise
        """
        try:
            parsed = urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            
            # Get or create robots parser
            if base_url not in self.robots_parsers:
                robots_url = urljoin(base_url, '/robots.txt')
                rp = RobotFileParser()
                rp.set_url(robots_url)
                try:
                    rp.read()
                except Exception:
                    # If robots.txt doesn't exist, allow access
                    rp = None
                self.robots_parsers[base_url] = rp
            
            rp = self.robots_parsers[base_url]
            if rp is None:
                return True
            
            return rp.can_fetch('*', url)
            
        except Exception as e:
            self.logger.debug(f"Error checking robots.txt: {e}")
            return True  # Allow by default if check fails
    
    def _fetch_with_requests(self, url: str) -> Optional[str]:
        """
        Fetch URL content using requests.
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content or None if failed
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            self.logger.error(f"Request failed for {url}: {e}")
            return None
    
    def _fetch_with_selenium(self, url: str) -> Optional[str]:
        """
        Fetch URL content using Selenium (for dynamic content).
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content or None if failed
        """
        if not self.use_selenium:
            return self._fetch_with_requests(url)
        
        try:
            self.driver.get(url)
            
            # Wait for page to load
            WebDriverWait(self.driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Additional wait for dynamic content
            time.sleep(2)
            
            return self.driver.page_source
            
        except (TimeoutException, WebDriverException) as e:
            self.logger.error(f"Selenium fetch failed for {url}: {e}")
            return None
    
    def _extract_with_selectors(
        self,
        soup: BeautifulSoup,
        selectors: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Extract data using CSS selectors.
        
        Args:
            soup: BeautifulSoup object
            selectors: Dictionary mapping field names to CSS selectors
            
        Returns:
            Dictionary with extracted data
        """
        data = {}
        
        for field, selector in selectors.items():
            try:
                elements = soup.select(selector)
                if elements:
                    # If multiple elements, join them
                    if len(elements) == 1:
                        data[field] = elements[0].get_text(strip=True)
                    else:
                        data[field] = ' '.join(
                            elem.get_text(strip=True) for elem in elements
                        )
                else:
                    data[field] = ''
            except Exception as e:
                self.logger.debug(f"Error extracting {field}: {e}")
                data[field] = ''
        
        return data
    
    def _extract_basic_info(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """
        Extract basic information from page.
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            Dictionary with basic page information
        """
        data = {}
        
        # Title
        title = soup.find('title')
        data['title'] = title.get_text(strip=True) if title else ''
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        data['description'] = (
            meta_desc.get('content', '') if meta_desc else ''
        )
        
        # Main heading
        h1 = soup.find('h1')
        data['heading'] = h1.get_text(strip=True) if h1 else ''
        
        # All text content (first 1000 chars)
        text = soup.get_text(separator=' ', strip=True)
        data['content'] = text[:1000] if text else ''
        
        # Links
        links = soup.find_all('a', href=True)
        data['links'] = [
            urljoin(soup.find('base', href=True)['href'] if soup.find('base', href=True) else '', link['href'])
            for link in links[:20]  # Limit to 20 links
        ]
        
        return data
    
    def __del__(self) -> None:
        """Cleanup Selenium driver on deletion."""
        if hasattr(self, 'driver') and self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass

