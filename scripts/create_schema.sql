-- PostgreSQL Database Schema for Text-to-SQL Agent
-- Run this script to create all required tables and indexes

-- Enable pg_trgm extension for fuzzy text matching
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ============================================================================
-- METADATA TABLES
-- ============================================================================

-- Table: metadata_entries
-- Purpose: Store database schema metadata for fuzzy search and mapping
CREATE TABLE IF NOT EXISTS metadata_entries (
    id SERIAL PRIMARY KEY,
    table_name VARCHAR(255) NOT NULL,
    column_name VARCHAR(255) NOT NULL,
    data_type VARCHAR(100) NOT NULL,
    description TEXT,
    business_aliases TEXT[],  -- Array of business term aliases
    is_searchable BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_table_column UNIQUE (table_name, column_name)
);

-- Create trigram indexes for fuzzy matching
CREATE INDEX IF NOT EXISTS idx_metadata_table_name_trgm 
    ON metadata_entries USING gin (table_name gin_trgm_ops);
    
CREATE INDEX IF NOT EXISTS idx_metadata_column_name_trgm 
    ON metadata_entries USING gin (column_name gin_trgm_ops);
    
CREATE INDEX IF NOT EXISTS idx_metadata_aliases_trgm 
    ON metadata_entries USING gin (business_aliases gin_trgm_ops);

-- Full-text search index
CREATE INDEX IF NOT EXISTS idx_metadata_description_fts 
    ON metadata_entries USING gin (to_tsvector('english', description));

-- ============================================================================
-- BUSINESS TERMINOLOGY
-- ============================================================================

-- Table: business_term_mappings
-- Purpose: Map business terms to database schema elements
CREATE TABLE IF NOT EXISTS business_term_mappings (
    id SERIAL PRIMARY KEY,
    term_alias VARCHAR(255) NOT NULL UNIQUE,  -- e.g., "USNC", "GBV", "Q4 2024"
    mapping_type VARCHAR(50) NOT NULL,  -- 'column', 'filter', 'time_period', 'metric'
    table_name VARCHAR(255),
    column_name VARCHAR(255),
    sql_expression TEXT,  -- For complex mappings
    value_mapping JSONB,  -- For value translations (e.g., USNC -> region_id IN (1,2))
    description TEXT,
    priority INTEGER DEFAULT 0,  -- Higher priority for disambiguation
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for fast term lookup
CREATE INDEX IF NOT EXISTS idx_term_alias 
    ON business_term_mappings (term_alias);
    
CREATE INDEX IF NOT EXISTS idx_term_type 
    ON business_term_mappings (mapping_type);

-- ============================================================================
-- AUDIT AND LOGGING
-- ============================================================================

-- Table: audit_logs
-- Purpose: Immutable audit trail of all queries (append-only)
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    query_id UUID NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    user_query TEXT NOT NULL,
    generated_sql TEXT,
    execution_status VARCHAR(50) NOT NULL,  -- 'success', 'error', 'timeout'
    execution_time_ms INTEGER,
    row_count INTEGER,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    metadata JSONB,  -- Additional context data
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Prevent updates and deletes (append-only)
    CONSTRAINT no_updates CHECK (created_at IS NOT NULL)
);

-- Indexes for audit log queries
CREATE INDEX IF NOT EXISTS idx_audit_query_id 
    ON audit_logs (query_id);
    
CREATE INDEX IF NOT EXISTS idx_audit_session_id 
    ON audit_logs (session_id);
    
CREATE INDEX IF NOT EXISTS idx_audit_created_at 
    ON audit_logs (created_at DESC);

-- ============================================================================
-- VERIFICATION SYSTEM
-- ============================================================================

-- Table: verification_requests
-- Purpose: Track query verification requests for analyst review
CREATE TABLE IF NOT EXISTS verification_requests (
    id SERIAL PRIMARY KEY,
    request_id UUID NOT NULL UNIQUE,
    query_id UUID NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    user_query TEXT NOT NULL,
    generated_sql TEXT NOT NULL,
    query_result JSONB,  -- Sample of results
    requester_notes TEXT,
    analyst_notes TEXT,
    status VARCHAR(50) DEFAULT 'pending',  -- 'pending', 'reviewed', 'approved', 'flagged'
    reviewed_by VARCHAR(255),
    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP,
    
    CONSTRAINT valid_status CHECK (status IN ('pending', 'reviewed', 'approved', 'flagged'))
);

-- Indexes for verification tracking
CREATE INDEX IF NOT EXISTS idx_verification_status 
    ON verification_requests (status);
    
CREATE INDEX IF NOT EXISTS idx_verification_requested_at 
    ON verification_requests (requested_at DESC);

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function: Update updated_at timestamp automatically
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_metadata_entries_updated_at 
    BEFORE UPDATE ON metadata_entries 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_business_term_mappings_updated_at 
    BEFORE UPDATE ON business_term_mappings 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- SAMPLE DATA FOR TESTING
-- ============================================================================

-- Insert sample business term mappings
INSERT INTO business_term_mappings (term_alias, mapping_type, sql_expression, description) VALUES
    ('GBV', 'metric', 'SUM(gross_booking_value)', 'Gross Booking Value - total bookings'),
    ('revenue', 'metric', 'SUM(net_revenue)', 'Net revenue after fees'),
    ('bookings', 'metric', 'COUNT(booking_id)', 'Number of bookings'),
    ('Q1', 'time_period', 'EXTRACT(QUARTER FROM date_column) = 1', 'First quarter (Jan-Mar)'),
    ('Q2', 'time_period', 'EXTRACT(QUARTER FROM date_column) = 2', 'Second quarter (Apr-Jun)'),
    ('Q3', 'time_period', 'EXTRACT(QUARTER FROM date_column) = 3', 'Third quarter (Jul-Sep)'),
    ('Q4', 'time_period', 'EXTRACT(QUARTER FROM date_column) = 4', 'Fourth quarter (Oct-Dec)')
ON CONFLICT (term_alias) DO NOTHING;

-- Grant permissions (adjust role names as needed)
-- GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO your_app_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO your_app_user;

-- Display schema summary
SELECT 'Schema created successfully!' AS status;
SELECT 'Tables created:' AS info, 
       COUNT(*) AS table_count 
FROM information_schema.tables 
WHERE table_schema = 'public' 
  AND table_type = 'BASE TABLE'
  AND table_name IN ('metadata_entries', 'business_term_mappings', 'audit_logs', 'verification_requests');
