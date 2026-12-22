-- Atomic and repeatable: DO is one transaction even when run directly by psql.
-- A brief exclusive lock prevents writes between preflight and constraint creation.
DO $$
DECLARE
    expected_columns SMALLINT[];
    existing_constraint RECORD;
    invalid_count BIGINT;
    duplicate_count BIGINT;
BEGIN
    PERFORM set_config('lock_timeout', '5s', true);
    LOCK TABLE vehicle_positions IN ACCESS EXCLUSIVE MODE;

    SELECT COUNT(*) INTO invalid_count
    FROM vehicle_positions
    WHERE vehicle_id IS NULL OR vehicle_id ~ '^[[:space:]]*$'
       OR vehicle_timestamp IS NULL;

    IF invalid_count > 0 THEN
        RAISE EXCEPTION 'Migration stopped: % observations have missing or blank keys.', invalid_count
            USING HINT = 'Review and explicitly resolve these records before rerunning; no rows were deleted.';
    END IF;

    SELECT COUNT(*) INTO duplicate_count
    FROM (
        SELECT vehicle_id, vehicle_timestamp
        FROM vehicle_positions
        GROUP BY vehicle_id, vehicle_timestamp
        HAVING COUNT(*) > 1
    ) duplicates;

    IF duplicate_count > 0 THEN
        RAISE EXCEPTION 'Migration stopped: % duplicate observation key groups.', duplicate_count
            USING HINT = 'Review and explicitly resolve duplicates before rerunning; no rows were deleted.';
    END IF;

    SELECT ARRAY[
        (SELECT attnum FROM pg_attribute
         WHERE attrelid = 'vehicle_positions'::regclass AND attname = 'vehicle_id' AND NOT attisdropped),
        (SELECT attnum FROM pg_attribute
         WHERE attrelid = 'vehicle_positions'::regclass AND attname = 'vehicle_timestamp' AND NOT attisdropped)
    ] INTO expected_columns;

    SELECT contype, conkey, condeferrable INTO existing_constraint
    FROM pg_constraint
    WHERE conrelid = 'vehicle_positions'::regclass
      AND conname = 'uq_vehicle_timestamp';

    IF FOUND THEN
        IF existing_constraint.contype <> 'u'
           OR existing_constraint.conkey IS DISTINCT FROM expected_columns
           OR existing_constraint.condeferrable THEN
            RAISE EXCEPTION 'Migration stopped: uq_vehicle_timestamp exists with an incompatible definition.';
        END IF;
    ELSE
        ALTER TABLE vehicle_positions
            ADD CONSTRAINT uq_vehicle_timestamp UNIQUE (vehicle_id, vehicle_timestamp);
    END IF;

    ALTER TABLE vehicle_positions
        ALTER COLUMN vehicle_id SET NOT NULL,
        ALTER COLUMN vehicle_timestamp SET NOT NULL;
END;
$$;
