# Epstein email analysis

Collaborative repo for textual and graphic analysis of Epstein emails released by House Oversight Committee.

See `email-parse.ipynb` for more details.

To run notebook, download emails [from here](https://drive.google.com/drive/folders/1hTNH5woIRio578onLGElkTWofUSWRoH_) and place the folder `TEXT` in the root of this directory.

## Upload CSV file to GCS bucket
* Create & activate virtual env: `python -m venv venv` then `source venv/bin/activate`
* Install requirements: `pip install google-cloud-storage google-cloud-bigquery python-dotenv`
* Add GCS details to `.env`
* Upload CSV: `python upload_to_gcs.py path/to/your/file.csv --destination custom-name.csv`
* OR: upload direct to BigQuery: `python load_json_to_bigquery.py processed/all_emails_with_dates.ndjson`