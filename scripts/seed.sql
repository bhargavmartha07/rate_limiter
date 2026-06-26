CREATE TABLE IF NOT EXISTS clients (
    id SERIAL PRIMARY KEY,
    client_id VARCHAR(255) NOT NULL UNIQUE,
    api_key VARCHAR(255) NOT NULL,
    api_key_hash VARCHAR(64) NOT NULL UNIQUE,
    max_requests INTEGER NOT NULL,
    window_seconds INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO clients (client_id, api_key, api_key_hash, max_requests, window_seconds) VALUES
    ('client-free', '$2b$04$81J9ZcjCWyAdNbBjwyKQWu9uFcBUUftdBYlQb71NT6U8e3ce0YpfG', '4552a382064a9d3b34352eb5f5db72540c6f2b2530457f714823ed907a53c4d8', 5, 60),
    ('client-pro', '$2b$04$.5egGDJae3ijy6k0ZhUsJe8l96ENmhaPpl1l.SZz4LnSRBuSs074W', 'c6029e4ce1e44050a0b8f478634ee3b12bee28fb58d1e142249309f8f8d73163', 50, 60),
    ('client-enterprise', '$2b$04$H9tyeHvy00GvmWPxDwmF7eV8qQwnMxMkbu9pmATMK3YRbVDmy5BCi', 'e2e43b13405f96e3926dcec16db2c02a77f0ce2d8dd19f1cf51f6951b60ef674', 1000, 60)
ON CONFLICT (client_id) DO NOTHING;
