import argparse
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from skyfield.api import load, EarthSatellite, wgs84
from datetime import datetime, timezone
import os
import shutil
from PIL import Image

GROUP_URLS = {
    'iss': 'https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=tle',
    'gps': 'https://celestrak.org/NORAD/elements/gp.php?GROUP=gps-ops&FORMAT=tle',
    'planet': 'https://celestrak.org/NORAD/elements/gp.php?GROUP=planet&FORMAT=tle',
    'starlink': 'https://celestrak.org/NORAD/elements/gp.php?GROUP=starlink&FORMAT=tle',
}

COLORS = [
    (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 165, 0), (128, 0, 128),
    (0, 255, 255), (255, 192, 203), (255, 255, 0), (0, 128, 0), (255, 0, 255),
]

def parse_tle_data(text, group=None):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    satellites = []
    i = 0
    while i < len(lines) - 2:
        name = lines[i]
        line1 = lines[i + 1]
        line2 = lines[i + 2]
        if line1.startswith('1 ') and line2.startswith('2 '):
            if group == 'iss':
                if 'ZARYA' in name.upper() or 'ISS' in name.upper():
                    satellites.append((name, line1, line2))
            else:
                satellites.append((name, line1, line2))
        i += 3
    return satellites

def fetch_group(group, max_sats=None):
    if group not in GROUP_URLS:
        raise ValueError(f"Supported groups: {list(GROUP_URLS.keys())}")
    url = GROUP_URLS[group]
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    sats = parse_tle_data(response.text, group)
    if not sats:
        raise RuntimeError(f"No valid TLEs parsed for group '{group}'")
    if max_sats:
        sats = sats[:max_sats]
    return sats

def propagate_ground_track(sat, start_utc, duration_hours, steps):
    ts = load.timescale()
    if start_utc.tzinfo is None:
        start_utc = start_utc.replace(tzinfo=timezone.utc)
    elif start_utc.tzinfo != timezone.utc:
        start_utc = start_utc.astimezone(timezone.utc)

    t_start = ts.from_datetime(start_utc)
    delta_days = duration_hours / 24.0
    t_end = t_start + delta_days
    t = ts.linspace(t_start, t_end, steps)

    geocentric = sat.at(t)
    subpoint = wgs84.subpoint(geocentric)
    df = pd.DataFrame({
        'lat': subpoint.latitude.degrees,
        'lon': subpoint.longitude.degrees,
    })
    return df

def main():
    parser = argparse.ArgumentParser(description="Satellite Ground Track & Coverage Visualizer")
    parser.add_argument('--group', type=str, default='iss', help='Constellation group: iss, gps, planet, starlink')
    parser.add_argument('--max_sats', type=int, default=None, help='Limit number of satellites')
    parser.add_argument('--duration', type=float, default=24.0, help='Propagation duration in hours')
    parser.add_argument('--steps', type=int, default=300, help='Number of time steps for animation')
    parser.add_argument('--swath', type=float, default=1000.0, help='Swath width in km (0 to disable)')
    parser.add_argument('--start', type=str, default=None, help='Start time UTC (YYYY-MM-DDTHH:MM:SS)')
    parser.add_argument('--gif-frames', type=int, default=80, help='Number of frames to export for GIF (40-120 recommended)')
    args = parser.parse_args()

    if args.start:
        start_utc = datetime.fromisoformat(args.start).replace(tzinfo=timezone.utc)
    else:
        start_utc = datetime.now(timezone.utc)

    print(f"Using start time (UTC): {start_utc.isoformat()}")
    print(f"Fetching {args.group.upper()} TLEs...")

    satellites = fetch_group(args.group, args.max_sats)
    print(f"Loaded {len(satellites)} satellites. Propagating...")

    ts = load.timescale()
    dfs = []
    for idx, (name, line1, line2) in enumerate(satellites):
        sat = EarthSatellite(line1, line2, name, ts)
        df = propagate_ground_track(sat, start_utc, args.duration, args.steps)
        rgb = COLORS[idx % len(COLORS)]
        df['name'] = name.split(' ')[0] if ' ' in name else name
        df['color'] = f'rgb{rgb}'
        df['rgb'] = [rgb] * len(df)
        dfs.append(df)

    fig = go.Figure()

    for df in dfs:
        fig.add_trace(go.Scattergeo(
            lon=df['lon'],
            lat=df['lat'],
            mode='lines',
            line=dict(width=3, color=df['color'].iloc[0]),
            name=df['name'].iloc[0],
            hoverinfo='name'
        ))

    frames = []
    n_steps = args.steps
    for step in range(n_steps):
        frame_data = []
        for df in dfs:
            lat = df['lat'].iloc[step]
            lon = df['lon'].iloc[step]
            r, g, b = df['rgb'].iloc[step]

            frame_data.append(go.Scattergeo(
                lon=[lon], lat=[lat],
                mode='markers',
                marker=dict(size=14, color=f'rgb{r,g,b}'),
                showlegend=False,
                hoverinfo='text',
                text=df['name'].iloc[step]
            ))

            if args.swath > 0:
                radius_km = args.swath / 2
                radius_deg = radius_km / 111.32
                angles = np.linspace(0, 2 * np.pi, 36)
                dlat = radius_deg * np.cos(angles)
                dlon = radius_deg * np.sin(angles) / np.cos(np.radians(lat)) if abs(lat) < 89 else radius_deg * np.sin(angles)
                circle_lat = lat + dlat
                circle_lon = lon + dlon
                circle_lat = np.append(circle_lat, circle_lat[0])
                circle_lon = np.append(circle_lon, circle_lon[0])

                frame_data.append(go.Scattergeo(
                    lon=circle_lon.tolist(),
                    lat=circle_lat.tolist(),
                    mode='lines',
                    fill='toself',
                    fillcolor=f'rgba({r},{g},{b},0.25)',
                    line=dict(width=0),
                    showlegend=False,
                    hoverinfo='none'
                ))

        frames.append(go.Frame(data=frame_data, name=f"frame{step}"))

    fig.frames = frames

    fig.update_layout(
        title=f"{args.group.upper()} Ground Tracks {'& Coverage' if args.swath > 0 else ''} ({len(dfs)} satellites) – {start_utc.strftime('%Y-%m-%d %H:%M UTC')}",
        geo=dict(
            projection_type='natural earth',
            showland=True, landcolor='rgb(240,240,240)',
            showocean=True, oceancolor='rgb(200,230,255)',
            showcountries=True, countrycolor='gray',
            showlakes=True, lakecolor='rgb(200,230,255)'
        ),
        height=800,
        margin=dict(l=0, r=0, t=60, b=0),
        updatemenus=[dict(
            type="buttons",
            buttons=[
                dict(label="Play", method="animate", args=[None, {"frame": {"duration": 60, "redraw": True}, "fromcurrent": True, "mode": "immediate"}]),
                dict(label="Pause", method="animate", args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate"}])
            ],
            showactive=True, x=0.1, y=0, xanchor="right", yanchor="top"
        )],
        sliders=[dict(
            active=0,
            yanchor="top", xanchor="left",
            currentvalue={"font": {"size": 16}, "prefix": "Step: ", "visible": True, "xanchor": "right"},
            pad={"b": 10, "t": 50},
            len=0.9, x=0.1, y=0,
            steps=[dict(method="animate", args=[[f"frame{k}"], {"mode": "immediate", "frame": {"duration": 0, "redraw": True}}], label=str(k)) for k in range(n_steps)]
        )]
    )

    os.makedirs("assets", exist_ok=True)
    html_path = "assets/interactive_ground_track.html"
    fig.write_html(html_path, include_plotlyjs='cdn')
    print(f"Interactive HTML saved to: {html_path}")

    # Automated GIF & Screenshot
    print(f"Exporting {args.gif_frames} animation frames...")
    frames_dir = "assets/frames"
    os.makedirs(frames_dir, exist_ok=True)
    png_paths = []

    step_indices = np.linspace(0, n_steps - 1, min(args.gif_frames, n_steps), dtype=int)

    static_traces = fig.data

    for i, step_idx in enumerate(step_indices):
        temp_fig = go.Figure(data=static_traces, layout=fig.layout)

        frame = fig.frames[step_idx]
        if frame.data:
            for trace in frame.data:
                temp_fig.add_trace(trace)

        try:
            img_bytes = temp_fig.to_image(
                format="png",
                width=1200,
                height=800,
                scale=1.2
            )
        except Exception as e:
            print(f"Export failed at frame {i+1}: {e}")
            print("Make sure kaleido >=1.0.0 is installed: pip install --upgrade kaleido")
            return

        frame_path = os.path.join(frames_dir, f"frame_{i:04d}.png")
        with open(frame_path, "wb") as f:
            f.write(img_bytes)
        png_paths.append(frame_path)
        print(f"  Frame {i+1}/{len(step_indices)} (step {step_idx})", end="\r")

    print("\nCreating GIF...")
    images = [Image.open(p) for p in png_paths]

    gif_path = f"assets/{args.group}_animation.gif"
    images[0].save(
        gif_path,
        save_all=True,
        append_images=images[1:],
        duration=80,
        loop=0,
        optimize=True
    )

    screenshot_path = f"assets/{args.group}_screenshot.png"
    images[0].save(screenshot_path)

    print(f"GIF saved: {gif_path}")
    print(f"Screenshot saved: {screenshot_path}")

    # Cleanup
    shutil.rmtree(frames_dir)

if __name__ == "__main__":
    main()