import os
import xarray as xr
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString

IBTRAC_DIR = "other_data"
FORECAST_DIR = "forecast"
TRACK_FILE_NAME = "ECMWF_TC_tracks.h5"
WGS84 = 4326

def get_ibtracs(basin, sid):

    file_name = f"ibtracs.{basin}.list.v04r01.csv"
    track_path = os.path.join(IBTRAC_DIR, f"ibtracs.{basin}.list.v04r01.csv")
    assert os.path.exists(track_path), f"Could not find IBTrACS CSV in {IBTRAC_DIR}; Download here: https://www.ncei.noaa.gov/products/international-best-track-archive"

    ibtracs = pd.read_csv(track_path)
    ibtrac = ibtracs[ibtracs.SID == sid].copy()
    return ibtrac

def get_ensemble_tracks(date, storm):
    # Load HDF5 file
    track_path = os.path.join(FORECAST_DIR, date, "tracks", TRACK_FILE_NAME)
    ds = xr.open_datatree(track_path, engine="h5netcdf")

    # Access root dataset
    ds = ds["/"].to_dataset()

    # Find matching storm indices
    storm_idx = (ds["name"].values == storm).nonzero()[0]

    # Extract storm tracks
    records = []

    for idx in storm_idx:

        # Extract coordinates
        storm = ds.isel(storm=idx)

        lon = storm["lon"].values
        lat = storm["lat"].values

        # Remove missing coordinates
        valid = ~(pd.isna(lon) | pd.isna(lat))
        lon = lon[valid]
        lat = lat[valid]

        # Create LineString geometry
        if len(lon) >= 2:
            geometry = LineString(zip(lon, lat))

            records.append({
                "name": storm["name"].item(),
                "sid": storm["sid"].item(),
                "ensemble_number": storm["ensemble_number"].item(),
                "is_ensemble": storm["is_ensemble"].item(),
                "geometry": geometry
            })
    ensemble_tracks = gpd.GeoDataFrame(records, geometry="geometry", crs=WGS84)
    return ensemble_tracks


def get_impact_estimates(date, storm, iso3):

    # Load HDF5 file
    filename = f"{storm.upper()}_{iso3.upper()}_displaced_population.h5"
    impact_path = os.path.join(FORECAST_DIR, date, "impacts", filename)

    tree = xr.open_datatree(impact_path, engine="h5netcdf")

    try:
        ds = tree["/"].to_dataset()

        # Event-level impact estimates
        impact_estimates = pd.DataFrame({
            "event_id": ds["event_id"].values,
            "event_name": ds["event_name"].values,
            "date": ds["date"].values,
            "frequency": ds["frequency"].values,
            "at_event": ds["at_event"].values,
        })

        # Gridded impact estimates
        coords = ds["coord_exp"].values
        gridded_impacts = pd.DataFrame({
            "lon": coords[:, 0],
            "lat": coords[:, 1],
            "eai_exp": ds["eai_exp"].values,
        })

        # Convert to GeoDataFrame
        gridded_impacts = gpd.GeoDataFrame(
            gridded_impacts,
            geometry=gpd.points_from_xy(
                gridded_impacts["lon"],
                gridded_impacts["lat"]
            ),
            crs=WGS84
        )

    finally:
        tree.close()

    return impact_estimates, gridded_impacts