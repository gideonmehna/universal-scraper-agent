"""
CSV exporter module.

This module exports data to CSV files with proper formatting,
metadata, and timestamping.
"""

import logging
import csv
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime


class CSVExporter:
    """
    Exports data to CSV files.
    
    Handles:
    - Large datasets
    - Metadata headers
    - Timestamped filenames
    - Proper encoding
    
    Attributes:
        output_dir (Path): Output directory for CSV files
        logger (logging.Logger): Logger instance
    """
    
    def __init__(self, output_dir: str = 'output/') -> None:
        """
        Initialize CSV Exporter.
        
        Args:
            output_dir: Output directory path
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)
    
    def export(
        self,
        data: List[Dict[str, Any]],
        filename: str = 'scraped_data',
        include_metadata: bool = True
    ) -> str:
        """
        Export data to CSV file.
        
        Args:
            data: List of data records to export
            filename: Base filename (without extension)
            include_metadata: Whether to include metadata comments
            
        Returns:
            Path to the created CSV file
            
        Raises:
            ValueError: If data is empty
        """
        if not data:
            raise ValueError("No data to export")
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        csv_filename = f"{filename}_{timestamp}.csv"
        csv_path = self.output_dir / csv_filename
        
        try:
            # Get all unique keys from all records
            all_keys = set()
            for record in data:
                all_keys.update(record.keys())
            
            headers = sorted(all_keys)
            
            # Write CSV file
            with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(
                    csvfile,
                    fieldnames=headers,
                    extrasaction='ignore'
                )
                
                # Write metadata as comments if requested
                if include_metadata:
                    csvfile.write(
                        f"# Generated: {datetime.now().isoformat()}\n"
                    )
                    csvfile.write(f"# Records: {len(data)}\n")
                    csvfile.write(f"# Fields: {len(headers)}\n")
                    csvfile.write("#\n")
                
                # Write header
                writer.writeheader()
                
                # Write data
                for record in data:
                    # Convert all values to strings, handle None
                    clean_record = {
                        k: str(v) if v is not None else ''
                        for k, v in record.items()
                    }
                    writer.writerow(clean_record)
            
            self.logger.info(
                f"Exported {len(data)} records to CSV: {csv_path}"
            )
            
            return str(csv_path)
            
        except Exception as e:
            self.logger.error(f"CSV export error: {e}", exc_info=True)
            raise
    
    def export_with_chunks(
        self,
        data: List[Dict[str, Any]],
        filename: str = 'scraped_data',
        chunk_size: int = 10000
    ) -> List[str]:
        """
        Export large dataset in chunks.
        
        Args:
            data: List of data records
            filename: Base filename
            chunk_size: Number of records per file
            
        Returns:
            List of paths to created CSV files
        """
        if not data:
            return []
        
        file_paths = []
        
        for i in range(0, len(data), chunk_size):
            chunk = data[i:i + chunk_size]
            chunk_filename = f"{filename}_part{i//chunk_size + 1}"
            path = self.export(chunk, chunk_filename, include_metadata=True)
            file_paths.append(path)
        
        self.logger.info(
            f"Exported {len(data)} records in {len(file_paths)} files"
        )
        
        return file_paths

