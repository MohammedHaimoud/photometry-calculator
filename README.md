# Astro Photometry & Color Index Calculator

A modern, astronomy-themed Flask web app for calibrating star magnitudes and computing B–V color index.  
Upload your star lists for B and V filters, provide reference stars and exposure times, and instantly download calibrated magnitudes and B–V index in Excel.

## Features

- Upload B and V filter star lists (CSV/XLSX)
- Input reference stars (intensity & real magnitude) for each filter
- Specify exposure time for each filter
- Robust zero point estimation (median/mean, IQR outlier clipping)
- Output: Excel file with calibrated magnitudes, B–V index, reference tables, and metadata

## Quickstart

1. **Install dependencies:**  
   ```
   pip install -r requirements.txt
   ```
2. **Run the app:**  
   ```
   python app.py
   ```
3. **Visit in browser:**  
   [http://localhost:5000](http://localhost:5000)

## Example Input

See [examples/README.md](examples/README.md) for example files.

## License

MIT
