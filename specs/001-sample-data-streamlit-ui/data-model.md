# Data Model: Sample Data Generation and Streamlit UI Redesign

**Feature**: 001-sample-data-streamlit-ui  
**Date**: 2026-02-03  
**Phase**: 1 - Data Model Design

## Overview

This document defines the data structures, entities, and relationships for the sample data generation and Streamlit UI redesign feature. It covers both the sample dataset schema and the application data models.

## Sample Dataset Schema

### Entity Relationship Diagram

```
┌─────────────┐
│   regions   │
│─────────────│
│ id (PK)     │──┐
│ name        │  │
│ country     │  │
└─────────────┘  │
                 │ 1:N
                 │
┌──────────────┐ │
│  customers   │◄┘
│──────────────│
│ id (PK)      │──┐
│ name         │  │
│ email        │  │
│ region_id(FK)│  │
│ created_at   │  │
└──────────────┘  │
                  │ 1:N
                  │
┌──────────────┐  │
│    orders    │◄─┘
│──────────────│
│ id (PK)      │──┐
│ customer_id  │  │
│   (FK)       │  │
│ order_date   │  │
│ status       │  │
│ total_amount │  │
└──────────────┘  │
                  │ 1:N
                  │
┌───────────────┐ │
│ transactions  │◄┘
│───────────────│
│ id (PK)       │
│ order_id (FK) │──┐
│ product_id(FK)│  │
│ quantity      │  │
│ unit_price    │  │
│ subtotal      │  │
└───────────────┘  │
                   │ N:1
                   │
┌──────────────┐   │
│   products   │◄──┘
│──────────────│
│ id (PK)      │
│ name         │
│ category     │
│ price        │
│ stock_qty    │
└──────────────┘
```

### 1. Regions Table

**Purpose**: Geographic regions for customer segmentation

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Unique region identifier |
| name | VARCHAR(100) | NOT NULL, UNIQUE | Region name (e.g., "North America", "EMEA") |
| country | VARCHAR(100) | NULLABLE | Country or region code (e.g., "USA", "UK") |

**Sample Data** (10 records):
- US regions: West, East, Midwest, South
- International: Canada, UK, Germany, France, Japan, Australia

**Business Rules**:
- Each region must have a unique name
- Country is optional for multi-country regions

### 2. Customers Table

**Purpose**: Customer accounts and profiles

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Unique customer identifier |
| name | VARCHAR(200) | NOT NULL | Customer full name |
| email | VARCHAR(200) | NOT NULL, UNIQUE | Customer email address |
| region_id | INTEGER | FOREIGN KEY → regions(id) | Customer's region |
| created_at | TIMESTAMP | NOT NULL | Account creation timestamp |

**Sample Data** (200 records):
- Realistic names generated via Faker
- Email format: `{first}.{last}@{domain}.com`
- Distributed across all 10 regions
- Created dates: 2023-01-01 to 2025-12-31

**Business Rules**:
- Email must be unique and valid format
- Every customer must belong to a region
- created_at cannot be in the future

**Data Distribution**:
- 40% in North American regions
- 35% in European regions
- 25% in Asia-Pacific regions

### 3. Products Table

**Purpose**: Product catalog

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Unique product identifier |
| name | VARCHAR(200) | NOT NULL | Product name |
| category | VARCHAR(100) | NOT NULL | Product category |
| price | DECIMAL(10,2) | NOT NULL, CHECK (price > 0) | Current product price |
| stock_quantity | INTEGER | NOT NULL, CHECK (stock_quantity >= 0) | Available inventory |

**Sample Data** (100 records):
- Categories: Electronics, Clothing, Home & Garden, Sports, Books
- Price range: $5 - $2,000
- Stock range: 0 - 1,000 units

**Business Rules**:
- Price must be positive
- Stock quantity cannot be negative
- Product names should be unique within category

**Data Distribution**:
- 30% Electronics (higher prices)
- 25% Clothing
- 20% Home & Garden
- 15% Sports
- 10% Books

### 4. Orders Table

**Purpose**: Customer purchase orders

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Unique order identifier |
| customer_id | INTEGER | FOREIGN KEY → customers(id) | Customer who placed order |
| order_date | DATE | NOT NULL | Order placement date |
| status | VARCHAR(50) | NOT NULL, CHECK (status IN (...)) | Order status |
| total_amount | DECIMAL(10,2) | NOT NULL, CHECK (total_amount >= 0) | Total order value |

**Sample Data** (400 records):
- Order dates: 2024-01-01 to 2025-12-31
- Status values: pending, confirmed, shipped, delivered, cancelled
- Total amounts: Sum of associated transactions

**Business Rules**:
- Order date cannot be before customer created_at
- Status transitions: pending → confirmed → shipped → delivered
- total_amount must equal sum of transaction subtotals
- Orders can be cancelled at any stage

**Data Distribution**:
- Status: 5% pending, 10% confirmed, 15% shipped, 65% delivered, 5% cancelled
- Temporal: Higher volume in Q4 (holiday season)
- Customer: 20% of customers generate 80% of orders (power law)

### 5. Transactions Table

**Purpose**: Line items within orders (order-product association)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Unique transaction identifier |
| order_id | INTEGER | FOREIGN KEY → orders(id) | Associated order |
| product_id | INTEGER | FOREIGN KEY → products(id) | Product purchased |
| quantity | INTEGER | NOT NULL, CHECK (quantity > 0) | Number of units |
| unit_price | DECIMAL(10,2) | NOT NULL | Price per unit at time of purchase |
| subtotal | DECIMAL(10,2) | NOT NULL | quantity × unit_price |

**Sample Data** (290 records):
- Average 0.7 transactions per order (some orders have multiple products)
- Quantity range: 1-10 units
- unit_price may differ from current product.price (historical pricing)

**Business Rules**:
- quantity must be positive
- subtotal must equal quantity × unit_price
- unit_price is immutable (historical record)
- All transactions must reference valid order and product

**Data Distribution**:
- 60% single-item orders
- 30% two-item orders
- 10% three+ item orders
- Popular products appear more frequently

## Application Data Models

### 1. SampleDatasetConfig

**Purpose**: Configuration for a sample dataset

```python
@dataclass
class SampleDatasetConfig:
    name: str                          # Dataset identifier (e.g., "default", "large")
    path: Path                         # Path to dataset directory
    record_counts: Dict[str, int]      # Table name → record count
    schema_version: str                # Schema version for validation
    generated_at: datetime             # Generation timestamp
    seed: int                          # Random seed for reproducibility
    description: Optional[str] = None  # Human-readable description
```

**Example**:
```python
SampleDatasetConfig(
    name="default",
    path=Path("data/default"),
    record_counts={"customers": 200, "orders": 400, "products": 100, 
                   "regions": 10, "transactions": 290},
    schema_version="1.0.0",
    generated_at=datetime(2026, 2, 3),
    seed=42,
    description="Default e-commerce demo dataset (~1,000 records)"
)
```

### 2. DuckDBConnection

**Purpose**: Wrapper for DuckDB connection with sample data loaded

```python
@dataclass
class DuckDBConnection:
    dataset_config: SampleDatasetConfig
    connection: duckdb.DuckDBPyConnection
    tables_loaded: List[str]           # Names of loaded tables
    schema_validated: bool             # Schema validation status
    
    def execute_query(self, sql: str) -> pd.DataFrame:
        """Execute SQL and return results as DataFrame"""
        
    def get_table_schema(self, table_name: str) -> Dict[str, str]:
        """Get column names and types for a table"""
        
    def validate_schema(self) -> List[str]:
        """Validate loaded tables match expected schema, return errors"""
```

### 3. UISessionState

**Purpose**: Streamlit session state management

```python
@dataclass
class UISessionState:
    session_id: str = field(default_factory=lambda: str(uuid4()))
    active_dataset: str = "default"
    connection_mode: str = "sample"    # "sample" or "database"
    conversation_history: List[ConversationEntry] = field(default_factory=list)
    current_query_input: str = ""
    display_preferences: DisplayPreferences = field(default_factory=DisplayPreferences)
    
@dataclass
class ConversationEntry:
    query_id: UUID
    user_input: str
    generated_sql: str
    results: pd.DataFrame
    timestamp: datetime
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None

@dataclass
class DisplayPreferences:
    rows_per_page: int = 50
    show_sql_by_default: bool = True
    theme: str = "light"               # "light" or "dark"
    export_format: str = "csv"         # "csv" or "excel"
```

### 4. SampleDataGenerator

**Purpose**: Configuration and state for sample data generation

```python
@dataclass
class GeneratorConfig:
    num_customers: int = 200
    num_products: int = 100
    num_orders: int = 400
    num_regions: int = 10
    num_transactions: int = 290
    seed: int = 42
    date_range_start: date = field(default=date(2024, 1, 1))
    date_range_end: date = field(default=date(2025, 12, 31))
    output_path: Path = field(default=Path("data/default"))
    
@dataclass
class GenerationResult:
    config: GeneratorConfig
    tables_generated: Dict[str, int]   # Table name → record count
    file_sizes: Dict[str, int]         # Table name → file size (bytes)
    generation_time_seconds: float
    validation_errors: List[str]
```

## Data Validation Rules

### Cross-Table Referential Integrity

1. **customers.region_id → regions.id**
   - All customer region_ids must exist in regions table
   - Orphaned customers not allowed

2. **orders.customer_id → customers.id**
   - All orders must have valid customer_id
   - Orphaned orders not allowed

3. **transactions.order_id → orders.id**
   - All transactions must reference valid orders
   - Orphaned transactions not allowed

4. **transactions.product_id → products.id**
   - All transactions must reference valid products
   - Orphaned transactions not allowed

### Business Logic Validation

1. **Order Totals**
   ```sql
   -- Order total must equal sum of transaction subtotals
   SELECT o.id, o.total_amount, COALESCE(SUM(t.subtotal), 0) AS calculated_total
   FROM orders o
   LEFT JOIN transactions t ON o.id = t.order_id
   GROUP BY o.id, o.total_amount
   HAVING ABS(o.total_amount - COALESCE(SUM(t.subtotal), 0)) > 0.01
   ```

2. **Transaction Subtotals**
   ```sql
   -- Transaction subtotal must equal quantity × unit_price
   SELECT id, quantity, unit_price, subtotal, (quantity * unit_price) AS calculated
   FROM transactions
   WHERE ABS(subtotal - (quantity * unit_price)) > 0.01
   ```

3. **Temporal Consistency**
   ```sql
   -- Order date must be >= customer created_at
   SELECT o.id, o.order_date, c.created_at
   FROM orders o
   JOIN customers c ON o.customer_id = c.id
   WHERE o.order_date < c.created_at
   ```

4. **Stock Consistency** (at generation time)
   - Sum of quantities sold per product should not exceed reasonable multiples of stock
   - This is advisory (we allow "historical" sales exceeding current stock)

## Schema Versioning

### Version 1.0.0 (Initial)

**Tables**: regions, customers, products, orders, transactions

**Schema File**: `data/schemas/v1.0.0.json`

```json
{
  "version": "1.0.0",
  "tables": {
    "regions": {
      "columns": {
        "id": "int64",
        "name": "string",
        "country": "string"
      },
      "primary_key": ["id"],
      "indexes": []
    },
    "customers": {
      "columns": {
        "id": "int64",
        "name": "string",
        "email": "string",
        "region_id": "int64",
        "created_at": "timestamp[us]"
      },
      "primary_key": ["id"],
      "foreign_keys": [
        {"column": "region_id", "references": "regions(id)"}
      ]
    },
    "products": {
      "columns": {
        "id": "int64",
        "name": "string",
        "category": "string",
        "price": "decimal(10,2)",
        "stock_quantity": "int64"
      },
      "primary_key": ["id"]
    },
    "orders": {
      "columns": {
        "id": "int64",
        "customer_id": "int64",
        "order_date": "date32",
        "status": "string",
        "total_amount": "decimal(10,2)"
      },
      "primary_key": ["id"],
      "foreign_keys": [
        {"column": "customer_id", "references": "customers(id)"}
      ]
    },
    "transactions": {
      "columns": {
        "id": "int64",
        "order_id": "int64",
        "product_id": "int64",
        "quantity": "int64",
        "unit_price": "decimal(10,2)",
        "subtotal": "decimal(10,2)"
      },
      "primary_key": ["id"],
      "foreign_keys": [
        {"column": "order_id", "references": "orders(id)"},
        {"column": "product_id", "references": "products(id)"}
      ]
    }
  }
}
```

### Future Schema Evolution

**Version 1.1.0** (potential future addition):
- Add `categories` table (normalize product.category)
- Add `order_status_history` table (audit trail)
- Add `product_reviews` table (customer feedback)

**Migration Strategy**:
- New datasets use latest schema version
- Old datasets remain valid (backward compatible)
- Validation checks schema version, applies appropriate rules
- CLI flag: `--schema-version 1.0.0` to generate legacy datasets

## Data Dictionary Export

### Purpose
Generate human-readable documentation of sample dataset schema for users

### Format
Markdown file: `data/{dataset_name}/DATA_DICTIONARY.md`

### Content
```markdown
# Data Dictionary: {dataset_name}

Generated: {timestamp}
Schema Version: {version}
Total Records: {sum of all table records}

## Tables

### regions (10 records)
Geographic regions for customer segmentation

| Column | Type | Description | Constraints |
|--------|------|-------------|-------------|
| id | INTEGER | Unique region identifier | PRIMARY KEY |
| name | VARCHAR(100) | Region name | NOT NULL, UNIQUE |
| country | VARCHAR(100) | Country code | NULLABLE |

### customers (200 records)
...

## Relationships

- customers.region_id → regions.id (Many customers per region)
- orders.customer_id → customers.id (Many orders per customer)
- transactions.order_id → orders.id (Many line items per order)
- transactions.product_id → products.id (Many transactions per product)

## Sample Queries

### Total revenue by region
```sql
SELECT r.name, SUM(o.total_amount) AS revenue
FROM regions r
JOIN customers c ON r.id = c.region_id
JOIN orders o ON c.id = o.customer_id
WHERE o.status = 'delivered'
GROUP BY r.name
ORDER BY revenue DESC
```
...
```

## Conclusion

Data model is complete and validated. All entities, relationships, and validation rules are documented. Ready to generate API contracts in next phase.
