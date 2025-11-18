#!/usr/bin/env python3
"""
Load a local JSON/NDJSON file directly into BigQuery.

Usage:
    python load_json_to_bigquery.py <path_to_json>
    
Example:
    python load_json_to_bigquery.py processed/all_emails_with_dates2.ndjson
"""

import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google.cloud import bigquery


def load_config():
    """Load configuration from .env file."""
    load_dotenv()
    
    config = {
        'project_id': os.getenv('GCS_PROJECT_ID'),
        'credentials_path': os.getenv('GCS_CREDENTIALS_PATH'),
        'dataset_id': os.getenv('BQ_DATASET_ID'),
        'table_id': os.getenv('BQ_TABLE_ID')
    }
    
    # Validate required configuration
    missing = [key for key, value in config.items() if not value]
    if missing:
        raise ValueError(f"Missing required configuration in .env file: {', '.join(missing)}")
    
    return config


def ensure_dataset_exists(client, project_id, dataset_id, location='US'):
    """Create dataset if it doesn't exist."""
    dataset_ref = f"{project_id}.{dataset_id}"
    
    try:
        client.get_dataset(dataset_ref)
        print(f"✓ Dataset {dataset_ref} already exists")
    except Exception:
        print(f"Creating dataset {dataset_ref}...")
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = location
        client.create_dataset(dataset, timeout=30)
        print(f"✓ Created dataset {dataset_ref}")


def load_json_to_bigquery(json_path, config, write_disposition='WRITE_TRUNCATE', autodetect=True):
    """
    Load a local JSON/NDJSON file into BigQuery.
    
    Args:
        json_path: Path to local JSON file
        config: Dictionary with configuration
        write_disposition: WRITE_TRUNCATE (replace), WRITE_APPEND (add), or WRITE_EMPTY (fail if exists)
        autodetect: Whether to auto-detect schema from JSON
    """
    # Validate JSON file
    json_file = Path(json_path)
    if not json_file.exists():
        raise FileNotFoundError(f"JSON file not found: {json_path}")
    
    # Set up credentials
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = config['credentials_path']
    
    # Initialize BigQuery client
    print(f"Initializing BigQuery client...")
    client = bigquery.Client(project=config['project_id'])
    
    # Ensure dataset exists
    ensure_dataset_exists(client, config['project_id'], config['dataset_id'])
    
    # Construct table reference
    table_ref = f"{config['project_id']}.{config['dataset_id']}.{config['table_id']}"
    
    # Configure load job for newline-delimited JSON
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        autodetect=autodetect,
        write_disposition=write_disposition,
    )
    
    print(f"Loading data from {json_path}")
    print(f"  → File size: {json_file.stat().st_size:,} bytes")
    print(f"  → Destination: {table_ref}")
    print(f"  → Write mode: {write_disposition}")
    print(f"  → Auto-detect schema: {autodetect}")
    
    # Upload file and start load job
    with open(json_path, 'rb') as source_file:
        load_job = client.load_table_from_file(
            source_file,
            table_ref,
            job_config=job_config
        )
    
    print(f"Job started: {load_job.job_id}")
    print("Uploading and loading data...")
    
    # Wait for job to complete
    load_job.result()
    
    # Get destination table
    table = client.get_table(table_ref)
    
    print(f"✓ Successfully loaded {table.num_rows:,} rows into {table_ref}")
    print(f"  Schema: {len(table.schema)} columns")
    for field in table.schema:
        print(f"    - {field.name}: {field.field_type}")
    
    return table


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Load local JSON/NDJSON file into BigQuery'
    )
    parser.add_argument(
        'json_path',
        help='Path to local JSON or NDJSON file'
    )
    parser.add_argument(
        '--write-mode',
        choices=['truncate', 'append', 'empty'],
        default='truncate',
        help='Write mode: truncate (replace), append (add), or empty (fail if exists)'
    )
    parser.add_argument(
        '--no-autodetect',
        action='store_true',
        help='Disable schema auto-detection (table must already exist)'
    )
    parser.add_argument(
        '--dataset',
        help='Override dataset ID from .env',
        default=None
    )
    parser.add_argument(
        '--table',
        help='Override table ID from .env',
        default=None
    )
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        config = load_config()
        
        # Override config if specified
        if args.dataset:
            config['dataset_id'] = args.dataset
        if args.table:
            config['table_id'] = args.table
        
        # Map write mode to BigQuery constant
        write_modes = {
            'truncate': 'WRITE_TRUNCATE',
            'append': 'WRITE_APPEND',
            'empty': 'WRITE_EMPTY'
        }
        write_disposition = write_modes[args.write_mode]
        
        # Load data
        table = load_json_to_bigquery(
            args.json_path,
            config,
            write_disposition=write_disposition,
            autodetect=not args.no_autodetect
        )
        
        print(f"\n🎉 Data is now available in BigQuery!")
        print(f"Query it with: SELECT * FROM `{config['project_id']}.{config['dataset_id']}.{config['table_id']}` LIMIT 10")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
