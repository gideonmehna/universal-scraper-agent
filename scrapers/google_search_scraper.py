"""
Google Search scraper module.

This module provides functionality to search Google and extract
search results including titles, URLs, and descriptions.
"""

import logging
import time
from typing import Dict, List, Optional, Any
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus


class GoogleSearchScraper:
    """
    Scraper for Google Search results.
    
    Searches Google with keywords and extracts:
    - Title
    - URL
    - Description
    
    Handles pagination and respects rate limits.
    
    Attributes:
        rate_limit (int): Requests per minute
        logger (logging.Logger): Logger instance
        session (requests.Session): HTTP session
    """
    
    def __init__(self, rate_limit: int = 20) -> None:
        """
        Initialize Google Search Scraper.
        
        Args:
            rate_limit: Maximum requests per minute
        """
        self.rate_limit = rate_limit
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/91.0.4472.124 Safari/537.36'
            )
        })
    
    def search(
        self,
        keywords: List[str],
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search Google with keywords and extract results.
        
        Args:
            keywords: List of search keywords
            max_results: Maximum number of results to return
            
        Returns:
            List of result dictionaries with:
            - title: Result title
            - url: Result URL
            - description: Result description
            - position: Position in search results
        """
        all_results: List[Dict[str, Any]] = []
        
        # Rate limiting: calculate delay between requests
        delay = 60.0 / self.rate_limit if self.rate_limit > 0 else 1.0
        
        for keyword in keywords:
            try:
                self.logger.info(f"Searching Google for: {keyword}")
                results = self._search_keyword(keyword, max_results)
                all_results.extend(results)
                
                # Rate limiting between searches
                time.sleep(delay)
                
            except Exception as e:
                self.logger.error(
                    f"Error searching for '{keyword}': {e}",
                    exc_info=True
                )
                continue
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_results = []
        for result in all_results:
            if result['url'] not in seen_urls:
                seen_urls.add(result['url'])
                unique_results.append(result)
        
        self.logger.info(
            f"Collected {len(unique_results)} unique search results"
        )
        
        return unique_results[:max_results]
    
    def _search_keyword(
        self,
        keyword: str,
        max_results: int
    ) -> List[Dict[str, Any]]:
        """
        Search for a single keyword.
        
        Args:
            keyword: Search keyword
            max_results: Maximum results to return
            
        Returns:
            List of search result dictionaries
        """
        results: List[Dict[str, Any]] = []
        start = 0
        
        while len(results) < max_results:
            try:
                # Construct Google search URL
                query = quote_plus(keyword)
                url = f"https://www.google.com/search?q={query}&start={start}"
                
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                
                # Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Extract search results
                result_divs = soup.find_all('div', class_='g')
                
                if not result_divs:
                    # Try alternative selectors
                    result_divs = soup.find_all('div', {'data-ved': True})
                
                if not result_divs:
                    self.logger.warning("No results found on page")
                    break
                
                for idx, div in enumerate(result_divs):
                    if len(results) >= max_results:
                        break
                    
                    result = self._extract_result(div, start + idx)
                    if result:
                        results.append(result)
                
                # Check if there are more pages
                if len(result_divs) < 10:  # Google typically shows 10 per page
                    break
                
                start += 10
                time.sleep(2)  # Be respectful
                
            except requests.RequestException as e:
                self.logger.error(f"Request error: {e}")
                break
            except Exception as e:
                self.logger.error(f"Error parsing results: {e}")
                break
        
        return results
    
    def _extract_result(
        self,
        div: BeautifulSoup,
        position: int
    ) -> Optional[Dict[str, Any]]:
        """
        Extract a single search result from HTML.
        
        Args:
            div: BeautifulSoup element containing result
            position: Position in search results
            
        Returns:
            Result dictionary or None if extraction fails
        """
        try:
            # Extract title
            title_elem = div.find('h3')
            if not title_elem:
                title_elem = div.find('a', {'data-ved': True})
            title = title_elem.get_text(strip=True) if title_elem else ''
            
            # Extract URL
            link_elem = div.find('a', href=True)
            if link_elem:
                url = link_elem['href']
                # Clean Google redirect URLs
                if url.startswith('/url?q='):
                    from urllib.parse import parse_qs, urlparse
                    parsed = urlparse(url)
                    qs = parse_qs(parsed.query)
                    url = qs.get('q', [url])[0]
            else:
                return None
            
            # Extract description
            desc_elem = div.find('span', class_='aCOpRe')
            if not desc_elem:
                desc_elem = div.find('div', class_='VwiC3b')
            if not desc_elem:
                desc_elem = div.find('span', class_='st')
            description = desc_elem.get_text(strip=True) if desc_elem else ''
            
            if not title or not url:
                return None
            
            return {
                'title': title,
                'url': url,
                'description': description,
                'position': position + 1,
                'source': 'google_search'
            }
            
        except Exception as e:
            self.logger.debug(f"Error extracting result: {e}")
            return None

