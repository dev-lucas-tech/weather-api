CREATE TABLE weather_readings (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    city_id       bigint       NOT NULL,
    city          text         NOT NULL,
    country       char(2)      NOT NULL,
    temperature_c numeric(5,2) NOT NULL,
    feels_like_c  numeric(5,2) NOT NULL,
    humidity_pct  smallint     NOT NULL CHECK (humidity_pct BETWEEN 0 AND 100),
    pressure_hpa  integer      NOT NULL,
    wind_speed_ms numeric(5,2) NOT NULL CHECK (wind_speed_ms >= 0),
    condition_code smallint    NOT NULL,
    description   text         NOT NULL,
    observed_at   timestamptz  NOT NULL,
    collected_at  timestamptz  NOT NULL DEFAULT now(),
    CONSTRAINT weather_readings_city_observed_key UNIQUE (city_id, observed_at)
);

-- City names are searched ignoring case and accents ("Sao Paulo" finds "São Paulo").
-- unaccent() is not IMMUTABLE, so an index needs this wrapper with a fixed dictionary.
CREATE EXTENSION unaccent;

CREATE FUNCTION city_key(name text) RETURNS text
    LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT
    AS $$ SELECT lower(public.unaccent('public.unaccent'::regdictionary, name)) $$;

CREATE INDEX weather_readings_city_observed_idx
    ON weather_readings (city_key(city), observed_at DESC);
