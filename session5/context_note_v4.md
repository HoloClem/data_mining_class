Urbanmove is a shared bike company in Lyon, I want to study the pricing model of this company and how the bikes and scooters are used. Here is the definition of each column in trips_lyon.csv
File trips_lyon.csv: one row = one trip made by one user; 12 columns.
trip_id: the unique identifier of the trip. user_id: identifier of the customer.
start_time: timestamp of the trip start, recorded as text (format YYYY-MM-DD HH:MM:SS).
start_station_id, end_station_id: codes (format ST-100) of the station where the trip started and ended; they link to stations_metadata.csv.
vehicle_type: type of vehicle used, stored as text.
duration_minutes: time duration of the trip, in minutes.
distance_km: the distance user travelled, in kilometres. distance_meters: the distance user travelled, in metres.
battery_start_pct: battery charge of the vehicle at the start of the trip, in percent.
price_eur: price paid for the trip, in euros. applied_rate_per_min: price per minute applied to the trip, in euros per minute.

## Modelling

### 1. Target and features
- I want to predict price_eur, the price paid for one trip, in euros.
- The data is df_clean, my cleaned table from Session 3 (6,795 trips). It can be loaded with pd.read_csv("../data/trips_lyon_cleaned.csv").
- The features are duration_minutes (length of the trip in minutes), distance_km (distance in kilometres) and vehicle_type (stored in the data as "e-bike", "mechanical_bike" or "scooter", with an underscore in "mechanical_bike"). All three are known once the trip is over, so they can be used.
- vehicle_type is missing for 1,118 trips. This needs to be handled and reported.
- For the PCA, battery_start_pct (battery level at the start, in percent) can also be used.

### 2. Columns to leave out
- applied_rate_per_min, because it is part of how the price is calculated and would give away the answer.
- distance_meters, because it is the same information as distance_km.
- trip_id, user_id and the station ids, because they are identifiers and not measurements.

### 3. How success is measured
- The model learns on 80% of the trips and is tested on the other 20%, with random_state=42.
- I want R² and MAE (in euros) on the test set, with the same scores on the training set next to them.
- A result is trustworthy if the train and test scores are close and the coefficients make sense, for example the number of euros one extra minute adds.

### 4. What I found in my own run
- With PCA on duration, distance and battery, two components keep about 99% of the information.
- The price seems to follow a fixed rule based on duration and vehicle type. A score close to perfect is therefore expected, and it should be explained rather than presented as a success.

### 5. What I learned from the audit (v3)
- The 1,118 trips with a missing vehicle_type were all charged the same start fee as scooters (1.20 €). They may be scooters that were not labelled, but this is not confirmed.
- All vehicle types are charged 0.20 € per minute. Vehicle type only changes the start fee (1.00 € for bikes, 1.20 € for scooters).
- In my v2 runs, the two models used different base categories for vehicle_type, so their coefficients looked different even though their predictions were the same.
- The 99% from my PCA is the share of variance of the three columns I chose, not of all trip information.

### 6. What I learned from the post-mortem (v4)
- In v3 this note wrote "mechanical bike" with a space. One model hard-coded that name, so the 1,146 mechanical_bike trips matched no category and were silently counted as e-bikes. The test R² stayed at 1.0, so the score did not show the error.
- In v2 one model kept all vehicle categories together with an intercept, so its coefficients (±0.1 around an intercept of 1.1) could not be read as euros.
- distance_km and distance_meters are the same quantity in two units (distance_meters / distance_km = 1000 on every trip). Only distance_km is used.
