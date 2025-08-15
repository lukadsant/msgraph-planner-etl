-- Schema para armazenamento de tarefas do Microsoft Planner

CREATE TABLE "TIC_PLANNER_LOG_EXECUCOES" (
    id SERIAL PRIMARY KEY,
    rotina_nome TEXT NOT NULL,
    status TEXT NOT NULL,
    mensagem TEXT,
    dt_inicio TIMESTAMP NOT NULL,
    dt_fim TIMESTAMP NOT NULL,
    duracao INTERVAL,
    total_registros INT,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE plans (
    id TEXT PRIMARY KEY,
    name TEXT
);

CREATE TABLE buckets (
    id SERIAL PRIMARY KEY,
    name TEXT,
    plan_id TEXT REFERENCES plans(id)
);

CREATE TABLE users (
    id TEXT PRIMARY KEY,
    display_name TEXT
);

CREATE TABLE tasks (
    id TEXT PRIMARY KEY,
    title TEXT,
    bucket_id INTEGER REFERENCES buckets(id),
    plan_id TEXT REFERENCES plans(id),
    criador_id TEXT REFERENCES users(id),
    concluido_por_id TEXT REFERENCES users(id),
    start_date TIMESTAMP,
    due_date TIMESTAMP,
    completed_at TIMESTAMP,
    progress INTEGER,
    priority INTEGER,
    description_preview TEXT
);

CREATE TABLE task_responsaveis (
    task_id TEXT REFERENCES tasks(id) ON DELETE CASCADE,
    user_id TEXT REFERENCES users(id),
    PRIMARY KEY (task_id, user_id)
);

CREATE TABLE checklist_items (
    id SERIAL PRIMARY KEY,
    task_id TEXT REFERENCES tasks(id) ON DELETE CASCADE,
    title TEXT,
    is_checked BOOLEAN,
    last_modified_by_id TEXT REFERENCES users(id),
    last_modified_datetime TIMESTAMP
);

CREATE TABLE task_references (
    id SERIAL PRIMARY KEY,
    task_id TEXT REFERENCES tasks(id) ON DELETE CASCADE,
    alias TEXT,
    url TEXT
);

CREATE TABLE task_categories (
    id SERIAL PRIMARY KEY,
    task_id TEXT REFERENCES tasks(id) ON DELETE CASCADE,
    category_name TEXT,
    UNIQUE(task_id, category_name)
);