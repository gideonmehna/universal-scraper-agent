"""
Main entry point for Universal Scraper Agent.

Usage:
    python main.py config/projects/revine_churches.yaml
"""

import sys
import argparse
from pathlib import Path
from core.agent import UniversalScraperAgent


def main() -> None:
    """Main function to run the scraper agent."""
    parser = argparse.ArgumentParser(
        description='Universal Scraper Agent - Autonomous web scraping'
    )
    parser.add_argument(
        'config',
        type=str,
        help='Path to project configuration YAML file'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Validate config file exists
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Configuration file not found: {args.config}")
        sys.exit(1)
    
    try:
        # Create and run agent
        agent = UniversalScraperAgent(str(config_path))
        results = agent.run()
        
        print(f"\n✓ Scraping completed successfully!")
        print(f"✓ Collected {len(results)} records")
        print(f"✓ Check output/ directory for CSV files")
        
        sys.exit(0)
        
    except KeyboardInterrupt:
        print("\n\n⚠ Scraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()

