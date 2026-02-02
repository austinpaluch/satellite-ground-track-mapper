# Satellite Ground Track & Coverage Mapper

Interactive visualization of real satellite ground tracks and dynamic coverage swaths using live Two-Line Element (TLE) data from CelesTrak. Built with Skyfield for precise orbital propagation and Plotly for smooth, animated geospatial plots.

This tool demonstrates core skills in **space situational awareness**, **orbital mechanics**, and **scientific data visualization**

## Features

- Live TLE fetching from CelesTrak (dynamic GP queries)
- Ground track plotting for single satellites or full constellations
- Animated satellite positions with optional moving coverage footprints (swath)
- Export to interactive HTML (zoom, pan, play/pause)
- **Automated GIF & static screenshot generation**
- Supports popular groups: ISS, GPS, Planet Labs, Starlink

## Problem Statement

Satellite operators and Earth-observation companies need to visualize orbital paths and sensor coverage over time for mission planning, access analysis, constellation design, and collision avoidance. This project provides a clean, reproducible way to explore real operational data.

## Tech Stack

- **Skyfield** — High-precision SGP4 orbit propagation
- **Plotly** — Interactive animated geo visualizations
- **Pandas / NumPy** — Time-series data handling
- **Requests** — Fetching live TLEs
- **Pillow + Kaleido** — Automated frame export & GIF creation

## Results & Visuals

### ISS with Large Coverage Swath (2000 km)

![ISS Animation](assets/iss_animation.gif)  
*Animated ground track + sweeping coverage footprint*

![ISS Static Screenshot](assets/iss_screenshot.png)  
*Static view of full propagation*

### Planet Labs Constellation (20 satellites, 150 km swath)

![Planet Animation](assets/planet_animation.gif)  
*Dense EO constellation coverage animation*

![Planet Static Screenshot](assets/planet_screenshot.png)  
*Snapshot of multiple overlapping swaths*

### GPS Constellation (no swath)

![GPS Animation](assets/gps_animation.gif)  
*Global navigation satellite tracks*

(Generate these by running the commands below — GIFs and screenshots are created automatically.)

---

## How to Run

1. Install dependencies:
   ```bash
   pip install -r requirements.txt

Example commands:bash

# ISS with wide coverage
python src/main.py --group iss --swath 2000 --gif-frames 80

# Planet Labs constellation (limit satellites for performance)
python src/main.py --group planet --max_sats 20 --swath 150 --gif-frames 60

# GPS tracks only (faster, no coverage circles)
python src/main.py --group gps --swath 0 --gif-frames 100

# Starlink example (tracks only)
python src/main.py --group starlink --max_sats 30 --swath 0 --gif-frames 80

Options:

--group: iss | gps | planet | starlink
--max_sats: cap number of satellites (useful for large groups)
--duration: hours to propagate (default 24)
--steps: time steps for smoothness (default 300)
--swath: coverage width in km (0 = disable)
--gif-frames: number of frames in output GIF (40–120 recommended)

Outputs appear in assets/:

interactive_ground_track.html (interactive demo)
{group}_animation.gif
{group}_screenshot.png

## What I Learned

- Parsing and propagating real-time NORAD TLE data with Skyfield
- Coordinate transformations and sub-satellite point calculation
- Building performant, animated geospatial visualizations
- Automating scientific figure export (frames → GIF) for portfolio reproducibility
- Handling large constellations efficiently while keeping animations smooth

## Next Steps / Potential Extensions

- Add percentage coverage statistics over time or region
- Implement basic conjunction / close-approach detection
- 3D globe view combining orbit paths (integrate with Project 1)
- Support custom TLE input or other groups (Iridium, NOAA, etc.)
- Streamlit / Dash web interface for interactive parameter tuning

## Data Source

- Live Two-Line Elements from CelesTrak GP Queries.
- Groups are fetched dynamically to ensure up-to-date data.
- Built as part of a self-directed space-tech portfolio — transitioning from sales/automation to aerospace software engineering.

Feel free to open issues or contribute!