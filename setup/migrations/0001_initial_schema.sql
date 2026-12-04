-- 0001: initial schema. Idempotent (IF NOT EXISTS), so it is safe on databases that already have these tables.

-- TABLE users
CREATE TABLE IF NOT EXISTS users (
	id SERIAL NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	role VARCHAR(32) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (email)
);

-- TABLE connectors
CREATE TABLE IF NOT EXISTS connectors (
	id UUID NOT NULL, 
	module_id VARCHAR(32) NOT NULL, 
	integration VARCHAR(64) NOT NULL, 
	connection_id VARCHAR(128) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_connectors_integration_connection UNIQUE (integration, connection_id)
);
CREATE INDEX IF NOT EXISTS ix_connectors_module_id ON connectors (module_id);

-- TABLE projects
CREATE TABLE IF NOT EXISTS projects (
	id UUID NOT NULL, 
	module_id VARCHAR(32) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	description TEXT, 
	owner_user_id INTEGER, 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_projects_module_id ON projects (module_id);

-- TABLE project_connectors
CREATE TABLE IF NOT EXISTS project_connectors (
	project_id UUID NOT NULL, 
	connector_id UUID NOT NULL, 
	PRIMARY KEY (project_id, connector_id), 
	FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE CASCADE, 
	FOREIGN KEY(connector_id) REFERENCES connectors (id) ON DELETE CASCADE
);

-- TABLE compliance_policies
CREATE TABLE IF NOT EXISTS compliance_policies (
	id UUID NOT NULL, 
	module_id VARCHAR(32) NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	description TEXT, 
	version VARCHAR(32), 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_compliance_policies_module_code UNIQUE (module_id, code)
);
CREATE INDEX IF NOT EXISTS ix_compliance_policies_module_id ON compliance_policies (module_id);

-- TABLE compliance_controls
CREATE TABLE IF NOT EXISTS compliance_controls (
	id UUID NOT NULL, 
	policy_id UUID NOT NULL, 
	code VARCHAR(64) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	description TEXT, 
	severity VARCHAR(16) NOT NULL, 
	check_type VARCHAR(16) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_compliance_controls_policy_code UNIQUE (policy_id, code), 
	FOREIGN KEY(policy_id) REFERENCES compliance_policies (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_compliance_controls_policy_id ON compliance_controls (policy_id);

-- TABLE evidences
CREATE TABLE IF NOT EXISTS evidences (
	id UUID NOT NULL, 
	module_id VARCHAR(32) NOT NULL, 
	project_id UUID NOT NULL, 
	control_id UUID, 
	connector_id UUID, 
	title VARCHAR(200) NOT NULL, 
	evidence_type VARCHAR(32) NOT NULL, 
	source_ref VARCHAR(512), 
	storage_key VARCHAR(512), 
	collected_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE RESTRICT, 
	FOREIGN KEY(control_id) REFERENCES compliance_controls (id) ON DELETE SET NULL, 
	FOREIGN KEY(connector_id) REFERENCES connectors (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_evidences_control_id ON evidences (control_id);
CREATE INDEX IF NOT EXISTS ix_evidences_module_id ON evidences (module_id);
CREATE INDEX IF NOT EXISTS ix_evidences_project_id ON evidences (project_id);

-- TABLE reports
CREATE TABLE IF NOT EXISTS reports (
	id UUID NOT NULL, 
	module_id VARCHAR(32) NOT NULL, 
	project_id UUID, 
	policy_id UUID, 
	requested_by_user_id INTEGER, 
	title VARCHAR(200) NOT NULL, 
	format VARCHAR(8) NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	storage_key VARCHAR(512), 
	generated_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE SET NULL, 
	FOREIGN KEY(policy_id) REFERENCES compliance_policies (id) ON DELETE SET NULL, 
	FOREIGN KEY(requested_by_user_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_reports_module_id ON reports (module_id);
