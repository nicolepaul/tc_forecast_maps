"""Utility for mapping tropical cyclone ensemble tracks around a country of interest."""

import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
import cartopy.crs as ccrs
import cartopy.io.shapereader as shpreader
from shapely.ops import unary_union
from shapely.geometry import box

WGS84 = 4326

# ---------------------------------------------------------------
# Styling constants
# ---------------------------------------------------------------
WATER_COLOR = "#DCE6F4"         # pale blue, lighter than the probabilistic panel fill
LAND_COLOR = "#EDEDED"          # neutral gray, like the shared exposure/vulnerability panels
ISO3_COLOR = "#FFFFFF"          # country of interest
BORDER_COLOR = "#8C8C8C"        # mid gray adm0 outlines
ISO3_BORDER_COLOR = "dimgray"
ADM1_COLOR = "#A6A6A6"          # light gray dashed adm1 lines
ISO3_LINEWIDTH = 1.
TRACK_COLOR = "#B5413E"         # brick red, matches the event-specific outline
TRACK_LINEWIDTH = 0.8
TRACK_ALPHA = 0.55
LABEL_COLOR = ISO3_BORDER_COLOR
LABEL_PAD = 0.01
COUNTRY_LABEL_SIZE = 9
COUNTRY_LABEL_MIN_AREA = 0.01   # skip countries covering less than 1% of the frame
N_LABELS = 5

def _read_clean(path):
    """Read a Natural Earth layer in lon/lat and drop null or empty geometries."""
    gdf = gpd.read_file(path).to_crs(WGS84)
    return gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]


def plot_ensemble_tracks(
    ensemble_tracks,
    iso3,
    influence_km=300,
    pad=0.10,
    n_labels=N_LABELS,
    ax=None,
    figsize=(8,8),
    water_color=WATER_COLOR,
    land_color=LAND_COLOR,
    iso3_color=ISO3_COLOR,
    border_color=BORDER_COLOR,
    iso3_border_color=ISO3_BORDER_COLOR,
    adm1_color=ADM1_COLOR,
    iso3_linewidth=ISO3_LINEWIDTH,
    track_color=TRACK_COLOR,
    track_linewidth=TRACK_LINEWIDTH,
    track_alpha=TRACK_ALPHA,
    country_labels=True,
    country_label_size=COUNTRY_LABEL_SIZE,
    savepath=None,
    dpi=300,
):
    """
    Plot ensemble tracks over adm0 land boundaries, centred on a country of interest.

    Parameters
    ----------
    ensemble_tracks : GeoDataFrame
        One (Multi)LineString per ensemble member, with a valid CRS.
    iso3 : str
        ISO3 alpha code of the country of interest (Natural Earth ADM0_A3, e.g. "BHS").
    influence_km : float
        Track segments within this distance of the country help set the map extent.
    pad : float
        Fractional padding around the (square) extent.
    n_labels : int
        Maximum number of populated places to label in the country of interest.
    savepath : str or None
        If given, the figure is saved to this path.

    Styling defaults come from the module-level constants (WATER_COLOR, etc.)
    and can be overridden per call with the matching lowercase keyword.

    Returns
    -------
    fig, ax : the matplotlib Figure and the cartopy GeoAxes
    """
    ne = lambda cat, name: shpreader.natural_earth(
        resolution="10m", category=cat, name=name)

    # ----- Natural Earth data (public domain) -----
    world = _read_clean(ne("cultural", "admin_0_countries"))
    country = world[world["ADM0_A3"] == iso3]
    if country.empty:
        raise ValueError(f"No country with ADM0_A3 == '{iso3}' found")
    others = world[world["ADM0_A3"] != iso3]

    adm1 = _read_clean(ne("cultural", "admin_1_states_provinces_lines"))
    pp = _read_clean(ne("cultural", "populated_places"))
    pp = pp[pp["ADM0_A3"] == iso3]

    tracks = ensemble_tracks.to_crs(WGS84)
    tracks = tracks[tracks.geometry.notna() & ~tracks.geometry.is_empty]

    # ----- Square bounding box: country + track segments within influence_km -----
    c = country.total_bounds
    lon0, lat0 = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
    aeqd = f"+proj=aeqd +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m"
    zone = unary_union(
        country.to_crs(aeqd).buffer(influence_km * 1000).to_crs(WGS84).geometry)

    bounds = list(c)
    near = tracks[tracks.intersects(zone)]
    if not near.empty:
        t = gpd.clip(near, zone).total_bounds
        bounds = [min(c[0], t[0]), min(c[1], t[1]),
                  max(c[2], t[2]), max(c[3], t[3])]

    cx, cy = (bounds[0] + bounds[2]) / 2, (bounds[1] + bounds[3]) / 2
    half = max(bounds[2] - bounds[0], bounds[3] - bounds[1]) / 2 * (1 + pad)
    extent = [cx - half, cx + half, cy - half, cy + half]   # [W, E, S, N]

    # ----- Map -----
    proj = ccrs.PlateCarree()
    if ax is None:
        fig = plt.figure(figsize=figsize)
        ax = fig.add_subplot(1, 1, 1, projection=proj)
    else:
        fig = ax.figure
    ax.set_extent(extent, crs=proj)
    ax.set_facecolor(water_color)

    # Other land with adm0 borders
    ax.add_geometries(list(others.geometry), crs=proj, facecolor=land_color,
                      edgecolor=border_color, linewidth=0.8, zorder=1)

    # Country of interest: distinct fill, thicker boundary
    ax.add_geometries(list(country.geometry), crs=proj, facecolor=iso3_color,
                      edgecolor=iso3_border_color, linewidth=iso3_linewidth, zorder=2)

    # Light dashed adm1 boundaries
    ax.add_geometries(list(adm1.geometry), crs=proj, facecolor="none",
                      edgecolor=adm1_color, linewidth=0.5, linestyle="--", zorder=2)

    # Country labels (all caps), placed only if they fit within the visible country
    if country_labels:
        view = box(extent[0], extent[2], extent[1], extent[3])

        for _, r in world.iterrows():
            visible = r.geometry.intersection(view)

            if visible.is_empty:
                continue

            is_target = r["ADM0_A3"] == iso3

            # Skip countries below minimum visible area
            if not is_target and visible.area < COUNTRY_LABEL_MIN_AREA * view.area:
                continue

            # Determine label position
            if is_target:
                vb = visible.bounds
                x, y = (vb[0] + vb[2]) / 2, (vb[1] + vb[3]) / 2
                color = iso3_border_color
            else:
                pt = visible.representative_point()
                x, y = pt.x, pt.y
                color = border_color

            label = r["NAME"].replace(" ", "\n").upper()

            # Estimate whether the label fits within the visible bounding box
            minx, miny, maxx, maxy = visible.bounds
            label_width = max(len(line) for line in label.split("\n"))
            label_height = len(label.split("\n"))

            # Approximate text dimensions in map coordinates
            char_width = (maxx - minx) * 0.06 * country_label_size / 9
            line_height = (maxy - miny) * 0.10 * country_label_size / 9

            if label_width * char_width > (maxx - minx):
                continue

            if label_height * line_height > (maxy - miny):
                continue

            label = r["NAME"].replace(" ", "\n").upper()

            txt = ax.text(
                x, y, label,
                transform=proj,
                zorder=2.5,
                ha="center", va="center",
                fontsize=country_label_size,
                color=color,
                fontweight="bold",
                path_effects=[
                    pe.withStroke(linewidth=2, foreground=land_color)
                ]
            )

            fig.canvas.draw()

            # Text bounding box in display coordinates
            text_bbox = txt.get_window_extent(
                renderer=fig.canvas.get_renderer()
            )

            # Visible country bounding box in display coordinates
            minx, miny, maxx, maxy = visible.bounds

            country_bbox = ax.transData.transform([
                [minx, miny],
                [maxx, maxy]
            ])

            # Remove label if it extends beyond the visible country
            if (
                text_bbox.x0 < min(country_bbox[:, 0]) or
                text_bbox.x1 > max(country_bbox[:, 0]) or
                text_bbox.y0 < min(country_bbox[:, 1]) or
                text_bbox.y1 > max(country_bbox[:, 1])
            ):
                txt.remove()

    # Populated place labels for the country of interest
    for _, r in pp.nlargest(n_labels, "POP_MAX").iterrows():
        ax.plot(r.geometry.x, r.geometry.y, "o", color=LABEL_COLOR, ms=3,
                transform=proj, zorder=4,
                path_effects=[
            pe.withStroke(linewidth=2, foreground="white")
        ])
        ax.text(r.geometry.x + LABEL_PAD * half, r.geometry.y + LABEL_PAD * half, r["NAME"],
                fontsize=country_label_size, transform=proj, color=LABEL_COLOR, zorder=4,
                path_effects=[pe.withStroke(linewidth=2, foreground="white")])

    # Ensemble tracks (add_geometries also handles MultiLineStrings)
    ax.add_geometries(list(tracks.geometry), crs=proj, facecolor="none", 
                      edgecolor=track_color, linewidth=track_linewidth,
                      alpha=track_alpha, zorder=3)

    # Add proxy artist for legend
    ax.add_artist(
        Line2D(
            [], [],
            color=track_color,
            linewidth=track_linewidth,
            alpha=track_alpha,
            label="Forecast tracks (ECMWF)"
        )
    )

    if savepath is not None:
        fig.savefig(savepath, dpi=dpi, bbox_inches="tight")

    return fig, ax


import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator


def plot_impact_histogram(
    values,
    idmc_grid,
    ax=None,
    xlabel="Internal displacements",
    ylabel="Number of ensemble events",
    bins="auto",
    alpha=0.6,
    color=TRACK_COLOR,
    reported_color="#212121",
):
    """
    Plot an ensemble impact histogram with modelled and reported estimates.

    Parameters
    ----------
    values : array-like
        Ensemble impact estimates.
    idmc_grid : float
        Reported IDMC displacement estimate.
    n_ensemble : int
        Number of ensemble events.
    ax : matplotlib.axes.Axes, optional
        Existing axes to plot on. Creates new axes if None.
    xlabel, ylabel : str
        Axis labels.
    bins : str or int
        Histogram bin specification.
    alpha : float
        Histogram transparency.
    nbins : int
        Maximum number of major x-axis ticks.
    color : str
        Histogram and modelled estimate color.
    reported_color : str
        Reported estimate line color.
    """

    if ax is None:
        _, ax = plt.subplots()

    values = values.dropna()
    n_ensemble = values.shape[0]

    # Histogram
    ax.hist(
        values,
        bins=bins,
        edgecolor="white",
        linewidth=0.8,
        alpha=alpha,
        color=color,
    )

    # Modelled mean
    mean = values.mean()

    ax.axvline(
        mean,
        color=color,
        linestyle="--",
        linewidth=1.,
        label=f"Modelled (mean) = {mean:,.0f}",
    )

    # Reported estimate
    ax.axvline(
        idmc_grid,
        color=reported_color,
        linestyle="--",
        linewidth=1.,
        label=f"Reported (IDMC) = {idmc_grid:,.0f}",
    )

    # Labels and formatting
    ax.set_xlabel(xlabel)
    ax.set_ylabel(f"{ylabel} (N={n_ensemble:,.0f})")

    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, _: f"{x/1e6:.1f}M")
    )

    ax.legend(frameon=False)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    return ax


def add_observed_track(ibtrac, ax, track_width=TRACK_LINEWIDTH+0.2, legend_loc="best"):

    ax.plot(
        ibtrac.LON,
        ibtrac.LAT,
        transform=ccrs.PlateCarree(),
        color="#212121",
        linewidth=1.,
        linestyle="-",
        zorder=10,
    )

    handles, labels = ax.get_legend_handles_labels()

    handles.append(
        Line2D([0], [0], color="#212121", linewidth=track_width, label="Observed track (IBTrACS)")
    )

    ax.legend(handles=handles, loc=legend_loc)

    return ax