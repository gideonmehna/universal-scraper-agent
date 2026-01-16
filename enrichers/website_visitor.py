"""
Website visitor module for data enrichment.

This module visits websites and extracts contact information,
social media links, and structured data.
"""

import logging
from typing import Dict, List, Optional, Any
from scrapers.web_scraper import WebScraper
from core.llm_brain import LLMBrain
import re


class WebsiteVisitor:
    """
    Visits websites and extracts enrichment data.
    
    Extracts:
    - Contact information (emails, phones)
    - Social media links
    - Structured data (JSON-LD, microdata)
    - Business information
    
    Attributes:
        llm_brain (LLMBrain): LLM integration for intelligent extraction
        web_scraper (WebScraper): Web scraper instance
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, llm_brain: Optional[LLMBrain] = None) -> None:
        """
        Initialize Website Visitor.
        
        Args:
            llm_brain: LLM brain instance for intelligent extraction
        """
        self.llm_brain = llm_brain
        self.web_scraper = WebScraper(use_selenium=False)
        self.logger = logging.getLogger(__name__)
    
    def visit(
        self,
        url: str,
        extract_contacts: bool = True
    ) -> Dict[str, Any]:
        """
        Visit a website and extract enrichment data.
        
        Args:
            url: Website URL to visit
            extract_contacts: Whether to extract contact information
            
        Returns:
            Dictionary with extracted data:
            - url: Website URL
            - contacts: List of contact strings
            - social_media: Dict of social media links
            - structured_data: Extracted structured data
            - business_info: Business information
        """
        try:
            self.logger.info(f"Visiting website: {url}")
            
            # Scrape the page
            scraped_data = self.web_scraper.scrape(url)
            
            if not scraped_data:
                return {'url': url, 'error': 'Failed to scrape'}
            
            # Get content for analysis
            content = (
                scraped_data.get('content', '') + ' ' +
                scraped_data.get('description', '') + ' ' +
                scraped_data.get('title', '')
            )
            
            result = {
                'url': url,
                'title': scraped_data.get('title', ''),
                'description': scraped_data.get('description', ''),
                'contacts': [],
                'social_media': {},
                'structured_data': {},
                'business_info': {}
            }
            
            # Extract contacts if requested
            if extract_contacts:
                if self.llm_brain:
                    result['contacts'] = self.llm_brain.extract_contacts(
                        content
                    )
                else:
                    result['contacts'] = self._extract_contacts_fallback(
                        scraped_data
                    )
            
            # Extract social media links
            result['social_media'] = self._extract_social_media(
                scraped_data.get('links', [])
            )
            
            # Extract structured data
            result['structured_data'] = self._extract_structured_data(
                scraped_data
            )
            
            # Extract business info
            result['business_info'] = self._extract_business_info(
                scraped_data
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error visiting {url}: {e}", exc_info=True)
            return {'url': url, 'error': str(e)}
    
    def _extract_contacts_fallback(
        self,
        scraped_data: Dict[str, Any]
    ) -> List[str]:
        """
        Fallback contact extraction using regex.
        
        Args:
            scraped_data: Scraped data dictionary
            
        Returns:
            List of contact strings
        """
        contacts = []
        content = scraped_data.get('content', '') + ' ' + \
                  scraped_data.get('description', '')
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, content)
        contacts.extend(emails)
        
        # Phone pattern
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phones = re.findall(phone_pattern, content)
        contacts.extend([''.join(p) for p in phones if p])
        
        return list(set(contacts))  # Remove duplicates
    
    def _extract_social_media(
        self,
        links: List[str]
    ) -> Dict[str, str]:
        """
        Extract social media links from page links.
        
        Args:
            links: List of URLs from the page
            
        Returns:
            Dictionary mapping platform names to URLs
        """
        social_media = {}
        
        patterns = {
            'facebook': r'facebook\.com',
            'twitter': r'(twitter\.com|x\.com)',
            'instagram': r'instagram\.com',
            'linkedin': r'linkedin\.com',
            'youtube': r'youtube\.com',
            'tiktok': r'tiktok\.com',
            'pinterest': r'pinterest\.com'
        }
        
        for link in links:
            if not link:
                continue
            
            link_lower = link.lower()
            for platform, pattern in patterns.items():
                if re.search(pattern, link_lower):
                    if platform not in social_media:
                        social_media[platform] = link
                    break
        
        return social_media
    
    def _extract_structured_data(
        self,
        scraped_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Extract structured data (JSON-LD, microdata).
        
        Args:
            scraped_data: Scraped data dictionary
            
        Returns:
            Dictionary with structured data
        """
        # This would require parsing the HTML for JSON-LD and microdata
        # For now, return empty dict
        # Full implementation would use BeautifulSoup to find
        # <script type="application/ld+json"> tags
        return {}
    
    def _extract_business_info(
        self,
        scraped_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Extract business information from page.
        
        Args:
            scraped_data: Scraped data dictionary
            
        Returns:
            Dictionary with business information
        """
        return {
            'name': scraped_data.get('title', ''),
            'description': scraped_data.get('description', '')
        }

