Here are dumps of TC forecasts for Melissa before landfall and about 24 hours before that. I'd use the earlier one – its mean prediction is closer to the actual figure and it's 100% cheating to use the forecast right before landfall to validate your forecast model.

Files you want to use:

tracks/ECMWF_TC_tracks.h5
(See below for the HDF5 file metadata)

These are the lat-lon locations of the tracks for all ensemble members for _all forecast storms_
The data are in two dimensions: storm and step (i.e. forecast time step).
If you extract `name` you can identify the indices of the storms that are for MELISSA.
This can let you filter the 2-d arrays of lat, lon and category for plotting. 

impacts/MELISSA_JAM_displaced_population.h5
(See below for the HDF5 file metadata)

To make a histogram of forecast displacement you want to get the `at_event` vector. This gives the estimated displacement for each of the 51 ensemble members.

TOP TIP: You can make the histogram look more 'professional' with some smoothing. By adding gaussian noise to each displacement estimate (I'd do it with sigma ~10-20% or something) you can turn the 51 ensemble predictions into 5100. The noise represents uncertainty (as represented by scaling of the impact function and the total population). Kam et al did this too IIRC.

If you want to add the modelled impacts to the map (maybe not necessary):
- `coord_exp` gives you the coordinates of each modelled point of exposure
- `eai_exp` gives you the average modelled displacement at each of these points




metadata for tracks/ECMWF_TC_tracks.h5:

```
netcdf ECMWF_TC_tracks {
dimensions:
        storm = 153 ;
        step = 1441 ;
variables:
        double max_sustained_wind(storm, step) ;
                max_sustained_wind:_FillValue = NaN ;
                max_sustained_wind:coordinates = "lat lon" ;
        double central_pressure(storm, step) ;
                central_pressure:_FillValue = NaN ;
                central_pressure:coordinates = "lat lon" ;
        double radius_max_wind(storm, step) ;
                radius_max_wind:_FillValue = NaN ;
                radius_max_wind:coordinates = "lat lon" ;
        double time_step(storm, step) ;
                time_step:_FillValue = NaN ;
                time_step:coordinates = "lat lon" ;
        double environmental_pressure(storm, step) ;
                environmental_pressure:_FillValue = NaN ;
                environmental_pressure:coordinates = "lat lon" ;
        string basin(storm, step) ;
                basin:coordinates = "lat lon" ;
        int64 time(storm, step) ;
                time:coordinates = "lat lon" ;
                time:units = "minutes since 2025-10-27 12:00:00" ;
                time:calendar = "proleptic_gregorian" ;
        int64 step(step) ;
        double lon(storm, step) ;
                lon:_FillValue = NaN ;
        double lat(storm, step) ;
                lat:_FillValue = NaN ;
        int64 storm(storm) ;
        string max_sustained_wind_unit(storm) ;
        string central_pressure_unit(storm) ;
        string name(storm) ;
        string sid(storm) ;
        int64 orig_event_flag(storm) ;
        string data_provider(storm) ;
        double id_no(storm) ;
                id_no:_FillValue = NaN ;
        int64 ensemble_number(storm) ;
        byte is_ensemble(storm) ;
                is_ensemble:dtype = "bool" ;
        int64 run_datetime(storm) ;
                run_datetime:units = "days since 2025-10-27 12:00:00" ;
                run_datetime:calendar = "proleptic_gregorian" ;
        int64 category(storm) ;
}
```


metadata for impacts/MELISSA_JAM_displaced_population.h5

```
netcdf MELISSA_JAM_displaced_population {
dimensions:
        phony_dim_2 = 51 ;
        phony_dim_3 = 542 ;
        phony_dim_4 = 2 ;
variables:
        double at_event(phony_dim_2) ;
        double coord_exp(phony_dim_3, phony_dim_4) ;
        int64 date(phony_dim_2) ;
        double eai_exp(phony_dim_3) ;
        int64 event_id(phony_dim_2) ;
        string event_name(phony_dim_2) ;
        double frequency(phony_dim_2) ;

// global attributes:
                string :haz_type = "TC" ;
                string :crs = "GEOGCRS[\"WGS 84\",DATUM[\"World Geodetic System 1984\",ELLIPSOID[\"WGS 84\",6378137,298.257223563,LENGTHUNIT[\"metre\",1]]],PRIMEM[\"Greenwich\",0,ANGLEUNIT[\"degree\",0.0174532925199433]],CS[ellipsoidal,2],AXIS[\"geodetic latitude (Lat)\",north,ORDER[1],ANGLEUNIT[\"degree\",0.0174532925199433]],AXIS[\"geodetic longitude (Lon)\",east,ORDER[2],ANGLEUNIT[\"degree\",0.0174532925199433]],ID[\"EPSG\",4326]]" ;
                string :frequency_unit = "1/year" ;
                :tot_value = 2738487.75 ;
                :aai_agg = 227031.741975628 ;
                string :unit = "people" ;

group: imp_mat {
  dimensions:
        phony_dim_0 = 20598 ;
        phony_dim_1 = 52 ;
  variables:
        double data(phony_dim_0) ;
        int64 indices(phony_dim_0) ;
        int64 indptr(phony_dim_1) ;

  // group attributes:
                :shape = 51LL, 542LL ;
  } // group imp_mat
}
```
