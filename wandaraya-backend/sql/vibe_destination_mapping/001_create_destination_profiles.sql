-- Vibe-to-destination mapping: destination area profile tables.

BEGIN;

CREATE TABLE IF NOT EXISTS destination_profiles (
    area_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    district TEXT NOT NULL,
    region TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    tags JSONB NOT NULL,
    price_level INTEGER NULL,
    crowd_level INTEGER NULL,
    month_suitability JSONB NULL,
    typical_stay_days_min INTEGER NULL,
    typical_stay_days_max INTEGER NULL,
    accessibility_score DOUBLE PRECISION NULL,
    hours_from_colombo DOUBLE PRECISION NULL,
    evidence_score DOUBLE PRECISION NOT NULL CHECK (evidence_score >= 0 AND evidence_score <= 1),
    source TEXT NOT NULL CHECK (source IN ('seed', 'kb', 'mixed', 'manual')),
    notes TEXT NULL,
    data_version TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT destination_profiles_price_level_chk
        CHECK (price_level IS NULL OR price_level BETWEEN 1 AND 4),
    CONSTRAINT destination_profiles_crowd_level_chk
        CHECK (crowd_level IS NULL OR crowd_level BETWEEN 1 AND 5)
);

COMMENT ON TABLE destination_profiles IS
'Contract-compatible destination AREA profiles for vibe-to-destination mapping. Numeric/seasonal estimates may be copied seed estimates (low evidence).';
COMMENT ON COLUMN destination_profiles.tags IS
'JSON object mapping allowed tag name to strength 0..1.';
COMMENT ON COLUMN destination_profiles.month_suitability IS
'JSON array of 12 values Jan..Dec (0..1), or NULL when not derivable.';
COMMENT ON COLUMN destination_profiles.notes IS
'Includes provenance notes; copied seed estimates must be marked as seed estimate, not from export.';

CREATE TABLE IF NOT EXISTS destination_profiles_generated (
    area_id TEXT PRIMARY KEY REFERENCES destination_profiles(area_id) ON DELETE CASCADE,
    data_version TEXT NOT NULL,
    radius_km DOUBLE PRECISION NOT NULL CHECK (radius_km > 0),
    radius_source TEXT NOT NULL,
    attraction_count INTEGER NOT NULL CHECK (attraction_count >= 0),
    average_distance_km DOUBLE PRECISION NULL,
    description TEXT NOT NULL DEFAULT '',
    description_source_attraction_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    tag_support JSONB NOT NULL DEFAULT '{}'::jsonb,
    estimate_provenance JSONB NOT NULL DEFAULT '{}'::jsonb,
    estimate_evidence_label TEXT NOT NULL DEFAULT 'low',
    estimate_evidence_score DOUBLE PRECISION NOT NULL DEFAULT 0.1 CHECK (estimate_evidence_score >= 0 AND estimate_evidence_score <= 1),
    missing_estimate_fields JSONB NOT NULL DEFAULT '[]'::jsonb,
    contract_ready BOOLEAN NOT NULL DEFAULT FALSE,
    source_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    built_from_export BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE destination_profiles_generated IS
'Generated metadata for export-derived destination area profiles. Source URLs are stored for generated outputs only.';

CREATE TABLE IF NOT EXISTS area_attraction_map (
    area_id TEXT NOT NULL REFERENCES destination_profiles(area_id) ON DELETE CASCADE,
    attraction_id BIGINT NOT NULL,
    distance_km DOUBLE PRECISION NULL,
    is_duplicate_name BOOLEAN NOT NULL DEFAULT FALSE,
    assignment_status TEXT NOT NULL DEFAULT 'assigned' CHECK (assignment_status IN ('assigned', 'unassigned', 'excluded')),
    data_version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (area_id, attraction_id)
);

CREATE INDEX IF NOT EXISTS idx_area_attraction_map_attraction_id
    ON area_attraction_map (attraction_id);
CREATE INDEX IF NOT EXISTS idx_area_attraction_map_area_id
    ON area_attraction_map (area_id);

COMMENT ON TABLE area_attraction_map IS
'Area-to-attraction mapping derived from raw export coordinates. Contains no secrets.';

COMMIT;
