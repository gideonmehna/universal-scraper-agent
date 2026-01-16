"""
LLM integration module for intelligent web analysis.

This module provides the LLMBrain class that interfaces with LLM providers
(Gemini/Claude) to analyze websites, extract structured data, and generate
search terms intelligently.
"""

import logging
import os
from typing import Dict, List, Optional, Any
import re

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    import anthropic
except ImportError:
    anthropic = None


class LLMBrain:
    """
    LLM integration for intelligent web scraping analysis.
    
    Provides methods to analyze websites, extract structured data,
    and generate search terms using LLM providers.
    
    Attributes:
        provider (str): LLM provider name ('gemini' or 'claude')
        api_key (Optional[str]): API key for the LLM provider
        model (Optional[str]): Model name to use
        logger (logging.Logger): Logger instance
    """
    
    def __init__(
        self,
        provider: str = 'gemini',
        api_key: Optional[str] = None,
        model: Optional[str] = None
    ) -> None:
        """
        Initialize the LLM Brain.
        
        Args:
            provider: LLM provider ('gemini' or 'claude')
            api_key: API key (if None, tries to get from environment)
            model: Model name (uses default if None)
            
        Raises:
            ValueError: If provider is invalid or API key is missing
        """
        self.provider = provider.lower()
        self.logger = logging.getLogger(__name__)
        
        # Get API key
        if api_key:
            self.api_key = api_key
        else:
            if self.provider == 'gemini':
                self.api_key = os.getenv('GEMINI_API_KEY')
            elif self.provider == 'claude':
                self.api_key = os.getenv('ANTHROPIC_API_KEY')
            else:
                self.api_key = None
        
        if not self.api_key:
            self.logger.warning(
                f"No API key provided for {self.provider}. "
                "Some features may not work."
            )
        
        # Set model
        if model:
            self.model = model
        else:
            if self.provider == 'gemini':
                self.model = 'gemini-pro'
            elif self.provider == 'claude':
                self.model = 'claude-3-opus-20240229'
            else:
                self.model = None
        
        # Initialize provider clients
        self._initialize_provider()
    
    def _initialize_provider(self) -> None:
        """
        Initialize the LLM provider client.
        
        Raises:
            ImportError: If required library is not installed
            ValueError: If provider is invalid
        """
        if self.provider == 'gemini':
            if genai is None:
                raise ImportError(
                    "google-generativeai not installed. "
                    "Install with: pip install google-generativeai"
                )
            if self.api_key:
                genai.configure(api_key=self.api_key)
        
        elif self.provider == 'claude':
            if anthropic is None:
                raise ImportError(
                    "anthropic not installed. "
                    "Install with: pip install anthropic"
                )
            if self.api_key:
                self.client = anthropic.Anthropic(api_key=self.api_key)
            else:
                self.client = None
        
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def analyze_website(self, url: str, html: str) -> Dict[str, Any]:
        """
        Analyze a website and extract key information.
        
        Args:
            url: Website URL
            html: HTML content of the page
            
        Returns:
            Dictionary with analysis results including:
            - title: Page title
            - description: Page description
            - main_content: Main content summary
            - structure: Page structure analysis
            - data_points: Potential data points found
        """
        if not self.api_key:
            self.logger.warning("No API key. Using fallback analysis.")
            return self._fallback_analysis(html)
        
        prompt = f"""Analyze this website and extract key information:

URL: {url}

HTML Content (first 5000 chars):
{html[:5000]}

Please provide a structured analysis in JSON format with:
- title: Page title
- description: Brief description
- main_content: Summary of main content
- structure: Analysis of page structure (navigation, sections, etc.)
- data_points: List of potential data points (contact info, products, etc.)

Return only valid JSON."""

        try:
            response = self._call_llm(prompt)
            # Try to parse JSON from response
            import json
            # Extract JSON from response if wrapped in markdown
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return json.loads(response)
        except Exception as e:
            self.logger.error(f"LLM analysis failed: {e}")
            return self._fallback_analysis(html)
    
    def extract_contacts(self, html: str) -> List[str]:
        """
        Extract contact information from HTML.
        
        Args:
            html: HTML content to analyze
            
        Returns:
            List of contact strings (emails, phones, addresses)
        """
        if not self.api_key:
            return self._fallback_extract_contacts(html)
        
        prompt = f"""Extract all contact information from this HTML:

{html[:5000]}

Return a JSON array of contact strings (emails, phone numbers, addresses).
Format: ["contact1", "contact2", ...]"""

        try:
            response = self._call_llm(prompt)
            import json
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                contacts = json.loads(json_match.group())
                return [str(c) for c in contacts if c]
            return []
        except Exception as e:
            self.logger.error(f"LLM contact extraction failed: {e}")
            return self._fallback_extract_contacts(html)
    
    def generate_search_terms(self, keywords: List[str]) -> List[str]:
        """
        Generate expanded search terms from base keywords.
        
        Args:
            keywords: Base keywords to expand
            
        Returns:
            List of expanded search terms
        """
        if not self.api_key:
            return keywords  # Return original if no API key
        
        prompt = f"""Generate 10-15 expanded search terms based on these keywords:
{', '.join(keywords)}

Include variations, synonyms, related terms, and common phrases.
Return a JSON array of strings."""

        try:
            response = self._call_llm(prompt)
            import json
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                terms = json.loads(json_match.group())
                return [str(t) for t in terms if t]
            return keywords
        except Exception as e:
            self.logger.error(f"LLM search term generation failed: {e}")
            return keywords
    
    def understand_page_structure(self, html: str) -> Dict[str, Any]:
        """
        Understand the structure of a web page.
        
        Args:
            html: HTML content to analyze
            
        Returns:
            Dictionary with structure information:
            - selectors: Suggested CSS selectors for data extraction
            - data_locations: Where different data types are located
            - navigation: Navigation structure
        """
        if not self.api_key:
            return self._fallback_structure_analysis(html)
        
        prompt = f"""Analyze the structure of this HTML page:

{html[:5000]}

Provide a JSON object with:
- selectors: Object mapping data types to CSS selectors
- data_locations: Array of objects describing where data is located
- navigation: Navigation structure if present

Return only valid JSON."""

        try:
            response = self._call_llm(prompt)
            import json
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return json.loads(response)
        except Exception as e:
            self.logger.error(f"LLM structure analysis failed: {e}")
            return self._fallback_structure_analysis(html)
    
    def _call_llm(self, prompt: str) -> str:
        """
        Call the LLM provider with a prompt.
        
        Args:
            prompt: Prompt text
            
        Returns:
            LLM response text
            
        Raises:
            RuntimeError: If API call fails
        """
        if self.provider == 'gemini':
            if not genai or not self.api_key:
                raise RuntimeError("Gemini not properly configured")
            
            model = genai.GenerativeModel(self.model)
            response = model.generate_content(prompt)
            return response.text
        
        elif self.provider == 'claude':
            if not self.client:
                raise RuntimeError("Claude not properly configured")
            
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            return message.content[0].text
        
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    def _fallback_analysis(self, html: str) -> Dict[str, Any]:
        """
        Fallback analysis when LLM is not available.
        
        Args:
            html: HTML content
            
        Returns:
            Basic analysis dictionary
        """
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, 'html.parser')
        
        title = soup.find('title')
        title_text = title.text if title else ''
        
        description = soup.find('meta', attrs={'name': 'description'})
        desc_text = description.get('content', '') if description else ''
        
        return {
            'title': title_text,
            'description': desc_text,
            'main_content': '',
            'structure': {},
            'data_points': []
        }
    
    def _fallback_extract_contacts(self, html: str) -> List[str]:
        """
        Fallback contact extraction using regex.
        
        Args:
            html: HTML content
            
        Returns:
            List of contact strings found
        """
        contacts = []
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, html)
        contacts.extend(emails)
        
        # Phone pattern (basic)
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phones = re.findall(phone_pattern, html)
        contacts.extend([''.join(p) for p in phones if p])
        
        return list(set(contacts))  # Remove duplicates
    
    def _fallback_structure_analysis(self, html: str) -> Dict[str, Any]:
        """
        Fallback structure analysis.
        
        Args:
            html: HTML content
            
        Returns:
            Basic structure dictionary
        """
        return {
            'selectors': {},
            'data_locations': [],
            'navigation': {}
        }

