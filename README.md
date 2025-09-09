# Ubuntu_Requests

Ubuntu-Inspired Image Fetcher

## Summary
Small Python tool to fetch images from the web into `Fetched_Images/`. It validates headers, streams downloads, avoids duplicates, and saves images with safe filenames.

## Usage
1. Create and activate venv: `python -m venv venv && source venv/Scripts/activate`
2. Install: `pip install -r requirements.txt`
3. Run: `python fetch_images.py`

## Notes
- `Fetched_Images/` is added to `.gitignore` by default.
- Respect copyrights and host policies before sharing downloaded images.

## License
MIT
