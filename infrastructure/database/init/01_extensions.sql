-- PostgreSQL initialization script for Dubai BizNavigator
-- Enables vector similarity search (pgvector) and UUID utilities.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;
