-- Bastionary DB migration
BEGIN;
CREATE TABLE entities (
    id BIGINT NOT NULL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description VARCHAR(1000),
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    deleted_at TIMESTAMP
);
CREATE TABLE entity_audits (
    id BIGINT NOT NULL PRIMARY KEY,
    entity_id BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    action VARCHAR(20) NOT NULL,
    changes TEXT
);
COMMIT;
