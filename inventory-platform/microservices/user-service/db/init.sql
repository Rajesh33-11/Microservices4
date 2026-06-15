-- User Service Database Schema

CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(200) NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'support'
                      CHECK (role IN ('admin','operations','warehouse','procurement','support')),
    team          VARCHAR(100),
    is_active     BOOLEAN      NOT NULL DEFAULT true,
    last_login    TIMESTAMP,
    created_at    TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);

-- Default admin user (password: Admin@123)
-- Change this immediately after first login!
INSERT INTO users (name, email, password_hash, role) VALUES
('Admin User', 'admin@company.com',
 'a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6:8f14e45fceea167a5a36dedd4bea2543d56a9f0b','admin');
