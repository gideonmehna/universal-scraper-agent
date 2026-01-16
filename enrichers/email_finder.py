"""
Email finder module for discovering email addresses.

This module finds email addresses from domains using various
methods including pattern-based extraction and optional APIs.
"""

import logging
import os
from typing import Dict, List, Optional, Any
import requests
import re


class EmailFinder:
    """
    Finds email addresses from domains.
    
    Uses:
    - Pattern-based extraction from websites
    - Hunter.io API (optional)
    - Common email patterns
    
    Attributes:
        llm_brain (Optional[LLMBrain]): LLM integration
        hunter_api_key (Optional[str]): Hunter.io API key
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, llm_brain: Optional[Any] = None) -> None:
        """
        Initialize Email Finder.
        
        Args:
            llm_brain: LLM brain instance (optional)
        """
        self.llm_brain = llm_brain
        self.hunter_api_key = os.getenv('HUNTER_API_KEY')
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
    
    def find_emails(
        self,
        domain: str,
        company_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find email addresses for a domain.
        
        Args:
            domain: Domain name (e.g., 'example.com')
            company_name: Company name for better results (optional)
            
        Returns:
            List of email dictionaries with:
            - email: Email address
            - confidence: Confidence score (0-1)
            - source: Source of the email
        """
        emails: List[Dict[str, Any]] = []
        
        # Try Hunter.io API if available
        if self.hunter_api_key:
            hunter_emails = self._find_with_hunter(domain, company_name)
            emails.extend(hunter_emails)
        
        # Try pattern-based extraction from website
        website_emails = self._find_from_website(domain)
        emails.extend(website_emails)
        
        # Generate common email patterns
        if company_name:
            pattern_emails = self._generate_email_patterns(
                domain, company_name
            )
            emails.extend(pattern_emails)
        
        # Deduplicate
        seen = set()
        unique_emails = []
        for email_dict in emails:
            email = email_dict['email'].lower()
            if email not in seen:
                seen.add(email)
                unique_emails.append(email_dict)
        
        self.logger.info(
            f"Found {len(unique_emails)} unique emails for {domain}"
        )
        
        return unique_emails
    
    def _find_with_hunter(
        self,
        domain: str,
        company_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find emails using Hunter.io API.
        
        Args:
            domain: Domain name
            company_name: Company name (optional)
            
        Returns:
            List of email dictionaries
        """
        if not self.hunter_api_key:
            return []
        
        try:
            url = 'https://api.hunter.io/v2/domain-search'
            params = {
                'domain': domain,
                'api_key': self.hunter_api_key
            }
            
            if company_name:
                params['company'] = company_name
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            emails = []
            
            if 'data' in data and 'emails' in data['data']:
                for email_data in data['data']['emails']:
                    emails.append({
                        'email': email_data.get('value', ''),
                        'confidence': email_data.get('confidence', 0) / 100,
                        'source': 'hunter.io',
                        'type': email_data.get('type', ''),
                        'position': email_data.get('position', '')
                    })
            
            return emails
            
        except Exception as e:
            self.logger.error(f"Hunter.io API error: {e}")
            return []
    
    def _find_from_website(self, domain: str) -> List[Dict[str, Any]]:
        """
        Find emails by scraping the website.
        
        Args:
            domain: Domain name
            
        Returns:
            List of email dictionaries
        """
        emails = []
        
        try:
            # Try common pages
            urls = [
                f"https://{domain}",
                f"https://{domain}/contact",
                f"https://{domain}/about",
                f"https://{domain}/contact-us"
            ]
            
            for url in urls:
                try:
                    response = self.session.get(url, timeout=10)
                    response.raise_for_status()
                    
                    # Extract emails from page
                    email_pattern = (
                        r'\b[A-Za-z0-9._%+-]+@' +
                        re.escape(domain) +
                        r'\b'
                    )
                    found_emails = re.findall(
                        email_pattern, response.text, re.IGNORECASE
                    )
                    
                    for email in found_emails:
                        emails.append({
                            'email': email.lower(),
                            'confidence': 0.7,
                            'source': 'website_scraping'
                        })
                    
                    # Limit to avoid too many requests
                    if emails:
                        break
                        
                except requests.RequestException:
                    continue
            
        except Exception as e:
            self.logger.debug(f"Error finding emails from website: {e}")
        
        return emails
    
    def _generate_email_patterns(
        self,
        domain: str,
        company_name: str
    ) -> List[Dict[str, Any]]:
        """
        Generate common email patterns.
        
        Args:
            domain: Domain name
            company_name: Company name
            
        Returns:
            List of potential email dictionaries
        """
        emails = []
        
        # Common patterns
        patterns = [
            'info',
            'contact',
            'hello',
            'support',
            'sales',
            'admin'
        ]
        
        # Generate from company name
        company_parts = company_name.lower().split()
        if company_parts:
            # First name + last name pattern
            if len(company_parts) >= 2:
                patterns.append(
                    f"{company_parts[0][0]}{company_parts[1]}"
                )
                patterns.append(
                    f"{company_parts[0]}.{company_parts[1]}"
                )
                patterns.append(
                    f"{company_parts[0]}_{company_parts[1]}"
                )
            
            # First word only
            patterns.append(company_parts[0])
        
        for pattern in patterns:
            emails.append({
                'email': f"{pattern}@{domain}",
                'confidence': 0.3,  # Low confidence for generated
                'source': 'pattern_generation'
            })
        
        return emails
    
    def validate_email(self, email: str) -> bool:
        """
        Validate an email address format.
        
        Args:
            email: Email address to validate
            
        Returns:
            True if valid format, False otherwise
        """
        pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'
        return bool(re.match(pattern, email))

