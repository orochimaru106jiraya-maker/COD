ALTER TABLE archive ADD COLUMN source INTEGER;
CREATE UNIQUE INDEX archive_source ON archive(source) WHERE source IS NOT NULL;
