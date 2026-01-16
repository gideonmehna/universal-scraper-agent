"""
Data cleaning and validation module.

This module contains the DataCleaner class that validates, cleans,
deduplicates, and normalizes scraped data according to schema
and quality requirements.
"""

import logging
from typing import Dict, List, Any, Optional, Set
from datetime import datetime
import re
from email_validator import validate_email, EmailNotValidError


class DataCleaner:
    """
    Cleans and validates scraped data.
    
    Provides methods to:
    - Remove duplicates
    - Validate data quality
    - Normalize formats
    - Filter incomplete records
    
    Attributes:
        schema (Dict): Data schema definition
        quality_requirements (Dict): Quality requirements
        logger (logging.Logger): Logger instance
    """
    
    def __init__(
        self,
        schema: Optional[Dict[str, Any]] = None,
        quality_requirements: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Initialize the Data Cleaner.
        
        Args:
            schema: Data schema definition with field types and requirements
            quality_requirements: Quality requirements (min completeness, etc.)
        """
        self.schema = schema or {}
        self.quality_requirements = quality_requirements or {}
        self.logger = logging.getLogger(__name__)
    
    def clean(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Clean and validate a list of data records.
        
        Performs:
        1. Deduplication
        2. Normalization
        3. Validation
        4. Quality filtering
        
        Args:
            data: List of raw data records
            
        Returns:
            List of cleaned and validated records
        """
        if not data:
            return []
        
        self.logger.info(f"Cleaning {len(data)} records")
        
        # Step 1: Normalize all records
        normalized = [self.normalize(record) for record in data]
        
        # Step 2: Deduplicate
        deduplicated = self.deduplicate(normalized)
        
        # Step 3: Validate and filter
        validated = [
            record for record in deduplicated
            if self.validate(record)
        ]
        
        self.logger.info(
            f"Cleaning complete: {len(data)} -> {len(validated)} valid records"
        )
        
        return validated
    
    def validate(self, record: Dict[str, Any]) -> bool:
        """
        Validate a single record against schema and quality requirements.
        
        Args:
            record: Data record to validate
            
        Returns:
            True if record is valid, False otherwise
        """
        # Check required fields
        required_fields = self.schema.get('required_fields', [])
        for field in required_fields:
            if field not in record or not record[field]:
                self.logger.debug(
                    f"Record missing required field: {field}"
                )
                return False
        
        # Check field types
        field_types = self.schema.get('field_types', {})
        for field, expected_type in field_types.items():
            if field in record and record[field] is not None:
                value = record[field]
                if not isinstance(value, expected_type):
                    # Try to convert
                    try:
                        if expected_type == str:
                            record[field] = str(value)
                        elif expected_type == int:
                            record[field] = int(value)
                        elif expected_type == float:
                            record[field] = float(value)
                        elif expected_type == bool:
                            record[field] = bool(value)
                    except (ValueError, TypeError):
                        self.logger.debug(
                            f"Field {field} has wrong type: "
                            f"{type(value)} != {expected_type}"
                        )
                        return False
        
        # Check quality requirements
        min_completeness = self.quality_requirements.get(
            'min_completeness', 0.5
        )
        completeness = self._calculate_completeness(record)
        if completeness < min_completeness:
            self.logger.debug(
                f"Record completeness too low: {completeness} < {min_completeness}"
            )
            return False
        
        # Validate specific field formats
        if 'email' in record and record['email']:
            if not self._validate_email(record['email']):
                return False
        
        if 'phone' in record and record['phone']:
            if not self._validate_phone(record['phone']):
                return False
        
        if 'url' in record and record['url']:
            if not self._validate_url(record['url']):
                return False
        
        return True
    
    def deduplicate(
        self,
        data: List[Dict[str, Any]],
        key_fields: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicate records from data.
        
        Args:
            data: List of data records
            key_fields: Fields to use for deduplication (default: all fields)
            
        Returns:
            List of unique records
        """
        if not data:
            return []
        
        if key_fields is None:
            # Use all fields for deduplication
            key_fields = list(data[0].keys()) if data else []
        
        seen: Set[str] = set()
        unique_records: List[Dict[str, Any]] = []
        
        for record in data:
            # Create a key from specified fields
            key_parts = [
                str(record.get(field, '')).lower().strip()
                for field in key_fields
            ]
            key = '|'.join(key_parts)
            
            if key and key not in seen:
                seen.add(key)
                unique_records.append(record)
        
        duplicates_removed = len(data) - len(unique_records)
        if duplicates_removed > 0:
            self.logger.info(f"Removed {duplicates_removed} duplicate records")
        
        return unique_records
    
    def normalize(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize a data record.
        
        Performs:
        - String trimming and lowercasing where appropriate
        - Date format normalization
        - Phone number formatting
        - URL normalization
        
        Args:
            record: Raw data record
            
        Returns:
            Normalized record
        """
        normalized = record.copy()
        
        # Normalize string fields
        string_fields = self.schema.get('string_fields', [])
        for field in string_fields:
            if field in normalized and normalized[field]:
                value = str(normalized[field]).strip()
                # Don't lowercase emails, URLs, or names
                if field not in ['email', 'url', 'name', 'title']:
                    value = value.lower()
                normalized[field] = value
        
        # Normalize email
        if 'email' in normalized and normalized['email']:
            normalized['email'] = normalized['email'].lower().strip()
        
        # Normalize URL
        if 'url' in normalized and normalized['url']:
            url = normalized['url'].strip()
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            normalized['url'] = url
        
        # Normalize phone
        if 'phone' in normalized and normalized['phone']:
            normalized['phone'] = self._normalize_phone(
                normalized['phone']
            )
        
        # Normalize dates
        date_fields = self.schema.get('date_fields', [])
        for field in date_fields:
            if field in normalized and normalized[field]:
                normalized[field] = self._normalize_date(
                    normalized[field]
                )
        
        return normalized
    
    def _calculate_completeness(self, record: Dict[str, Any]) -> float:
        """
        Calculate completeness score for a record.
        
        Args:
            record: Data record
            
        Returns:
            Completeness score between 0 and 1
        """
        if not record:
            return 0.0
        
        all_fields = set(record.keys())
        if self.schema.get('all_fields'):
            all_fields = set(self.schema['all_fields'])
        
        filled_fields = sum(
            1 for field in all_fields
            if field in record and record[field] and
            str(record[field]).strip()
        )
        
        if not all_fields:
            return 1.0
        
        return filled_fields / len(all_fields)
    
    def _validate_email(self, email: str) -> bool:
        """
        Validate an email address.
        
        Args:
            email: Email address to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            validate_email(email)
            return True
        except EmailNotValidError:
            return False
    
    def _validate_phone(self, phone: str) -> bool:
        """
        Validate a phone number.
        
        Args:
            phone: Phone number to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Remove common formatting
        cleaned = re.sub(r'[\s\-\(\)\.]', '', phone)
        # Check if it's mostly digits
        if not re.match(r'^\+?\d{7,15}$', cleaned):
            return False
        return True
    
    def _validate_url(self, url: str) -> bool:
        """
        Validate a URL.
        
        Args:
            url: URL to validate
            
        Returns:
            True if valid, False otherwise
        """
        url_pattern = re.compile(
            r'^https?://'  # http:// or https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+'
            r'[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE
        )
        return bool(url_pattern.match(url))
    
    def _normalize_phone(self, phone: str) -> str:
        """
        Normalize phone number format.
        
        Args:
            phone: Phone number string
            
        Returns:
            Normalized phone number
        """
        # Remove all non-digit characters except +
        cleaned = re.sub(r'[^\d+]', '', phone)
        return cleaned
    
    def _normalize_date(self, date_value: Any) -> str:
        """
        Normalize date format.
        
        Args:
            date_value: Date value (string, datetime, etc.)
            
        Returns:
            ISO format date string
        """
        if isinstance(date_value, datetime):
            return date_value.isoformat()
        
        if isinstance(date_value, str):
            # Try to parse common formats
            from dateutil import parser
            try:
                dt = parser.parse(date_value)
                return dt.isoformat()
            except (ValueError, TypeError):
                return date_value
        
        return str(date_value)

