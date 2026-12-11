CREATE TABLE IF NOT EXISTS users (
 id uuid PRIMARY KEY,email text UNIQUE NOT NULL,name text NOT NULL,
 role text NOT NULL CHECK(role IN ('admin','member')),password_hash text NOT NULL,active boolean NOT NULL DEFAULT true,
 failed integer NOT NULL DEFAULT 0,locked_until timestamptz,created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS sessions (
 token_hash text PRIMARY KEY,user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 expires_at timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS invites (
 id uuid PRIMARY KEY,email text NOT NULL,role text NOT NULL CHECK(role IN ('admin','member')),
 token_hash text UNIQUE NOT NULL,creator_id uuid NOT NULL REFERENCES users(id),expires_at timestamptz NOT NULL,
 used_at timestamptz,revoked_at timestamptz,created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS workgroups (
 id uuid PRIMARY KEY,name text UNIQUE NOT NULL,description text NOT NULL DEFAULT '',
 active boolean NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS imports (
 id uuid PRIMARY KEY,title text NOT NULL,source text NOT NULL,
 created_by uuid NOT NULL REFERENCES users(id),created_at timestamptz DEFAULT now(),
 rolled_back_at timestamptz
);
CREATE TABLE IF NOT EXISTS tasks (
 id uuid PRIMARY KEY, title text NOT NULL,description text DEFAULT '',workgroup_id uuid NOT NULL REFERENCES workgroups(id),
 owner text DEFAULT '',start_date date,end_date date,status text NOT NULL DEFAULT 'planned',
 priority text NOT NULL DEFAULT 'normal',progress integer NOT NULL DEFAULT 0,milestone boolean NOT NULL DEFAULT false,
 source_id text,source_file text,evidence text,validation text NOT NULL DEFAULT 'confirmed',
 version integer NOT NULL DEFAULT 1,import_id uuid REFERENCES imports(id),
 created_by uuid REFERENCES users(id),updated_by uuid REFERENCES users(id),
 created_at timestamptz DEFAULT now(),updated_at timestamptz DEFAULT now(),archived_at timestamptz,
 CHECK (status IN ('new','planned','doing','blocked','done','cancelled')),
 CHECK (priority IN ('high','normal','low')),
 CHECK (progress BETWEEN 0 AND 100),
 CHECK (status!='done' OR progress=100),
 CHECK (start_date IS NULL OR end_date IS NULL OR end_date>=start_date)
);
CREATE INDEX IF NOT EXISTS task_group_idx ON tasks(workgroup_id,end_date);
CREATE TABLE IF NOT EXISTS dependencies (
 task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 predecessor uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 PRIMARY KEY (task_id,predecessor),
 CHECK(task_id<>predecessor)
);
CREATE TABLE IF NOT EXISTS comments (
 id uuid PRIMARY KEY,task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 author_id uuid NOT NULL REFERENCES users(id),body text NOT NULL,created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS files (
 id uuid PRIMARY KEY,task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 author_id uuid NOT NULL REFERENCES users(id),filename text NOT NULL,mime text NOT NULL,
 content bytea NOT NULL,size integer NOT NULL,created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS decisions (
 id uuid PRIMARY KEY,title text NOT NULL,detail text DEFAULT '',status text DEFAULT 'open',
 workgroup_id uuid REFERENCES workgroups(id),due_date date,
 created_by uuid NOT NULL REFERENCES users(id),decided_by uuid REFERENCES users(id),
 decided_at timestamptz,created_at timestamptz DEFAULT now(),
 CHECK(status IN ('open','proposed','approved','rejected'))
);
CREATE TABLE IF NOT EXISTS changes (
 id bigserial PRIMARY KEY,at timestamptz DEFAULT now(),actor_id uuid REFERENCES users(id),
 entity text NOT NULL,entity_id text NOT NULL,operation text NOT NULL,
 before_data jsonb,after_data jsonb
);

-- Existing-database MFA migration (safe on repeated deploys).
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_secret text;
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_pending_secret text;
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_last_step bigint;
ALTER TABLE sessions ADD COLUMN IF NOT EXISTS mfa_ok boolean NOT NULL DEFAULT false;
