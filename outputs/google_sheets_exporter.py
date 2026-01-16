"""
Google Sheets exporter module.

This module exports data to Google Sheets using the Google Sheets API.
"""

import logging
import os
from typing import Dict, List, Optional, Any
from pathlib import Path

try:
    from google.oauth2.credentials import Credentials
    from google.oauth2.service_account import Credentials as ServiceAccountCredentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False


class GoogleSheetsExporter:
    """
    Exports data to Google Sheets.
    
    Creates or updates Google Sheets with scraped data.
    Handles authentication and formatting.
    
    Attributes:
        credentials_path (Optional[str]): Path to credentials file
        service: Google Sheets API service instance
        logger (logging.Logger): Logger instance
    """
    
    SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
    
    def __init__(self, credentials_path: Optional[str] = None) -> None:
        """
        Initialize Google Sheets Exporter.
        
        Args:
            credentials_path: Path to credentials JSON file
                            (service account or OAuth)
        """
        self.credentials_path = credentials_path
        self.service = None
        self.logger = logging.getLogger(__name__)
        
        if not GOOGLE_API_AVAILABLE:
            self.logger.warning(
                "Google API libraries not installed. "
                "Install with: pip install google-api-python-client "
                "google-auth-oauthlib"
            )
            return
        
        self._authenticate()
    
    def _authenticate(self) -> None:
        """
        Authenticate with Google Sheets API.
        
        Raises:
            FileNotFoundError: If credentials file doesn't exist
            Exception: If authentication fails
        """
        if not GOOGLE_API_AVAILABLE:
            return
        
        try:
            # Try service account first
            if self.credentials_path and Path(self.credentials_path).exists():
                creds = ServiceAccountCredentials.from_service_account_file(
                    self.credentials_path,
                    scopes=self.SCOPES
                )
                self.service = build('sheets', 'v4', credentials=creds)
                self.logger.info("Authenticated with service account")
                return
            
            # Try OAuth flow
            creds = None
            token_path = Path('token.json')
            
            if token_path.exists():
                from google.auth.transport.requests import Request
                creds = Credentials.from_authorized_user_file(
                    str(token_path), self.SCOPES
                )
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not self.credentials_path:
                        self.credentials_path = 'credentials.json'
                    
                    if not Path(self.credentials_path).exists():
                        raise FileNotFoundError(
                            f"Credentials file not found: {self.credentials_path}"
                        )
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_path, self.SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                
                # Save credentials for next time
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
            
            self.service = build('sheets', 'v4', credentials=creds)
            self.logger.info("Authenticated with OAuth")
            
        except Exception as e:
            self.logger.error(f"Authentication failed: {e}", exc_info=True)
            raise
    
    def export(
        self,
        data: List[Dict[str, Any]],
        sheet_name: str = 'Scraped Data',
        spreadsheet_id: Optional[str] = None
    ) -> str:
        """
        Export data to Google Sheets.
        
        Args:
            data: List of data records to export
            sheet_name: Name for the sheet
            spreadsheet_id: Existing spreadsheet ID (creates new if None)
            
        Returns:
            URL of the created/updated spreadsheet
            
        Raises:
            RuntimeError: If Google API is not available or auth fails
        """
        if not self.service:
            raise RuntimeError(
                "Google Sheets API not available. Check authentication."
            )
        
        if not data:
            self.logger.warning("No data to export")
            return ""
        
        try:
            # Create or get spreadsheet
            if spreadsheet_id:
                spreadsheet = self._get_spreadsheet(spreadsheet_id)
            else:
                spreadsheet = self._create_spreadsheet(sheet_name)
                spreadsheet_id = spreadsheet['spreadsheetId']
            
            # Prepare data
            headers = list(data[0].keys())
            values = [headers]
            
            for record in data:
                row = [str(record.get(header, '')) for header in headers]
                values.append(row)
            
            # Clear existing data and write new data
            range_name = f"{sheet_name}!A1"
            
            self.service.spreadsheets().values().clear(
                spreadsheetId=spreadsheet_id,
                range=f"{sheet_name}!A:Z"
            ).execute()
            
            body = {
                'values': values
            }
            
            self.service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"
            
            self.logger.info(
                f"Exported {len(data)} records to Google Sheets: {url}"
            )
            
            return url
            
        except HttpError as e:
            self.logger.error(f"Google Sheets API error: {e}", exc_info=True)
            raise
        except Exception as e:
            self.logger.error(f"Export error: {e}", exc_info=True)
            raise
    
    def _create_spreadsheet(self, title: str) -> Dict[str, Any]:
        """
        Create a new Google Spreadsheet.
        
        Args:
            title: Spreadsheet title
            
        Returns:
            Spreadsheet resource dictionary
        """
        spreadsheet = {
            'properties': {
                'title': title
            }
        }
        
        spreadsheet = self.service.spreadsheets().create(
            body=spreadsheet,
            fields='spreadsheetId'
        ).execute()
        
        return spreadsheet
    
    def _get_spreadsheet(self, spreadsheet_id: str) -> Dict[str, Any]:
        """
        Get an existing spreadsheet.
        
        Args:
            spreadsheet_id: Spreadsheet ID
            
        Returns:
            Spreadsheet resource dictionary
        """
        return self.service.spreadsheets().get(
            spreadsheetId=spreadsheet_id
        ).execute()

