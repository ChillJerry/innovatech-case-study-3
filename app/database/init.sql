
CREATE TABLE IF NOT EXISTS employees (
                                         id BIGSERIAL PRIMARY KEY,
                                         name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    department VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Pending',
    role VARCHAR(50) NOT NULL,
    workspace_instance_id VARCHAR(32),
    workspace_command_id VARCHAR(64),
    workspace_status VARCHAR(32) NOT NULL DEFAULT 'not_requested',
    workspace_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    workspace_error TEXT
    );
