-- ESTARA synthetic GPS/location metadata. Apply once to the existing Supabase database.
ALTER TABLE properties ADD COLUMN IF NOT EXISTS latitude NUMERIC(10,7);
ALTER TABLE properties ADD COLUMN IF NOT EXISTS longitude NUMERIC(10,7);
ALTER TABLE properties ADD COLUMN IF NOT EXISTS location_source VARCHAR(32);
ALTER TABLE properties ADD COLUMN IF NOT EXISTS location_verified BOOLEAN NOT NULL DEFAULT FALSE;
CREATE INDEX IF NOT EXISTS ix_properties_location_coordinates
    ON properties (latitude, longitude)
    WHERE latitude IS NOT NULL AND longitude IS NOT NULL;
