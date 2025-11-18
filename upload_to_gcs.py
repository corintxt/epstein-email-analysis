#!/usr/bin/env python3
"""
Upload a CSV file to Google Cloud Storage bucket.

    python upload_to_gcs.py <path_to_csv_file>
"""

import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from google.cloud import storage


def load_config():
    """Load configuration from .env file."""
    load_dotenv()
    
    config = {
        'project_id': os.getenv('GCS_PROJECT_ID'),
        'bucket_name': os.getenv('GCS_BUCKET_NAME'),
        'credentials_path': os.getenv('GCS_CREDENTIALS_PATH')
    }
    
    # Validate required configuration
    missing = [key for key, value in config.items() if not value]
    if missing:
        raise ValueError(f"Missing required configuration in .env file: {', '.join(missing)}")
    
    return config


def upload_csv_to_gcs(csv_path, config):
    """
    Upload a CSV file to Google Cloud Storage.
    
    Args:
        csv_path: Path to the CSV file to upload
        config: Dictionary with GCS configuration (project_id, bucket_name, credentials_path)
    """
    # Validate CSV file
    csv_file = Path(csv_path)
    if not csv_file.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    if not csv_file.suffix.lower() == '.csv':
        raise ValueError(f"File must be a CSV file: {csv_path}")
    
    # Set up credentials
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = config['credentials_path']
    
    # Initialize GCS client
    print(f"Initializing Google Cloud Storage client...")
    storage_client = storage.Client(project=config['project_id'])
    
    # Get bucket
    bucket = storage_client.bucket(config['bucket_name'])
    
    # Create blob with the same filename
    blob_name = csv_file.name
    blob = bucket.blob(blob_name)
    
    # Upload file
    print(f"Uploading {csv_file.name} to gs://{config['bucket_name']}/{blob_name}...")
    blob.upload_from_filename(csv_path)
    
    print(f"✓ Successfully uploaded {csv_file.name}")
    print(f"  File size: {csv_file.stat().st_size:,} bytes")
    print(f"  GCS URI: gs://{config['bucket_name']}/{blob_name}")
    
    return blob


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Upload a CSV file to Google Cloud Storage bucket'
    )
    parser.add_argument(
        'csv_path',
        help='Path to the CSV file to upload'
    )
    parser.add_argument(
        '--destination',
        help='Optional: destination name in bucket (default: same as filename)',
        default=None
    )
    
    args = parser.parse_args()
    
    try:
        # Load configuration
        config = load_config()
        
        # Upload file
        blob = upload_csv_to_gcs(args.csv_path, config)
        
        # If custom destination name was specified, rename the blob
        if args.destination and args.destination != blob.name:
            new_blob = blob.bucket.blob(args.destination)
            blob.bucket.copy_blob(blob, blob.bucket, args.destination)
            blob.delete()
            print(f"  Renamed to: gs://{config['bucket_name']}/{args.destination}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
