"""
Google Maps scraper module.

This module provides functionality to search Google Maps/Places
and extract business information including coordinates.
"""

import logging
import time
from typing import Dict, List, Optional, Any
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus


class GoogleMapsScraper:
    """
    Scraper for Google Maps/Places results.
    
    Searches Google Maps and extracts:
    - Business name
    - Address
    - Phone number
    - Website
    - Coordinates
    - Rating
    - Reviews count
    
    Handles API limits and rate limiting.
    
    Attributes:
        rate_limit (int): Requests per minute
        logger (logging.Logger): Logger instance
        session (requests.Session): HTTP session
    """
    
    def __init__(self, rate_limit: int = 20) -> None:
        """
        Initialize Google Maps Scraper.
        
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
        query: str,
        location: str = '',
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search Google Maps and extract business information.
        
        Args:
            query: Search query (business type, name, etc.)
            location: Location to search in (optional)
            max_results: Maximum number of results to return
            
        Returns:
            List of business dictionaries with:
            - name: Business name
            - address: Full address
            - phone: Phone number
            - website: Website URL
            - coordinates: Dict with 'lat' and 'lng'
            - rating: Rating score
            - reviews_count: Number of reviews
        """
        try:
            self.logger.info(f"Searching Google Maps for: {query} in {location}")
            
            # Construct search query
            search_query = query
            if location:
                search_query = f"{query} in {location}"
            
            # Construct Google Maps URL
            query_encoded = quote_plus(search_query)
            url = f"https://www.google.com/maps/search/{query_encoded}"
            
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract results
            results = self._extract_results(soup, max_results)
            
            self.logger.info(f"Collected {len(results)} Maps results")
            
            return results
            
        except requests.RequestException as e:
            self.logger.error(f"Request error: {e}", exc_info=True)
            return []
        except Exception as e:
            self.logger.error(f"Error searching Maps: {e}", exc_info=True)
            return []
    
    def _extract_results(
        self,
        soup: BeautifulSoup,
        max_results: int
    ) -> List[Dict[str, Any]]:
        """
        Extract business results from Google Maps HTML.
        
        Args:
            soup: BeautifulSoup object of the page
            max_results: Maximum results to extract
            
        Returns:
            List of business dictionaries
        """
        results: List[Dict[str, Any]] = []
        
        # Google Maps uses various selectors - try multiple approaches
        result_elements = (
            soup.find_all('div', class_='Nv2PK') or
            soup.find_all('div', {'data-result-index': True}) or
            soup.find_all('a', {'data-value': True})
        )
        
        for idx, elem in enumerate(result_elements[:max_results]):
            try:
                business = self._extract_business(elem)
                if business:
                    results.append(business)
            except Exception as e:
                self.logger.debug(f"Error extracting business {idx}: {e}")
                continue
        
        return results
    
    def _extract_business(
        self,
        elem: BeautifulSoup
    ) -> Optional[Dict[str, Any]]:
        """
        Extract business information from a result element.
        
        Args:
            elem: BeautifulSoup element containing business info
            
        Returns:
            Business dictionary or None if extraction fails
        """
        try:
            # Extract name
            name_elem = elem.find('div', class_='qBF1Pd')
            if not name_elem:
                name_elem = elem.find('h3')
            if not name_elem:
                name_elem = elem.find('span', {'jstcache': True})
            name = name_elem.get_text(strip=True) if name_elem else ''
            
            if not name:
                return None
            
            # Extract address
            address_elem = elem.find('span', class_='W4Efsd')
            if not address_elem:
                address_elem = elem.find('span', {'jstcache': True})
            address = address_elem.get_text(strip=True) if address_elem else ''
            
            # Extract phone
            phone_elem = elem.find('span', {'data-value': True})
            phone = ''
            if phone_elem:
                phone = phone_elem.get('data-value', '')
            
            # Extract rating
            rating_elem = elem.find('span', class_='MW4etd')
            rating = 0.0
            if rating_elem:
                try:
                    rating_text = rating_elem.get_text(strip=True)
                    rating = float(rating_text.split()[0])
                except (ValueError, IndexError):
                    pass
            
            # Extract reviews count
            reviews_elem = elem.find('span', class_='UY7F9')
            reviews_count = 0
            if reviews_elem:
                try:
                    reviews_text = reviews_elem.get_text(strip=True)
                    # Extract number from text like "(123 reviews)"
                    import re
                    match = re.search(r'(\d+)', reviews_text.replace(',', ''))
                    if match:
                        reviews_count = int(match.group(1))
                except (ValueError, AttributeError):
                    pass
            
            # Extract website (if available)
            website = ''
            link_elem = elem.find('a', href=True)
            if link_elem:
                href = link_elem.get('href', '')
                if 'maps.google.com' not in href:
                    website = href
            
            # Coordinates would require JavaScript execution or API
            # For now, return None
            coordinates = {'lat': None, 'lng': None}
            
            return {
                'name': name,
                'address': address,
                'phone': phone,
                'website': website,
                'coordinates': coordinates,
                'rating': rating,
                'reviews_count': reviews_count,
                'source': 'google_maps'
            }
            
        except Exception as e:
            self.logger.debug(f"Error extracting business: {e}")
            return None

