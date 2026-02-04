# Contract: Sample Data Generator

**Module**: `src/services/sample_data/generator.py`  
**Purpose**: Generate realistic sample datasets with configurable parameters  
**Version**: 1.0.0

## Public Interface

### CLI Command

```bash
python scripts/generate_sample_data.py \
  --output-dir data/my-dataset \
  --customers 500 \
  --products 200 \
  --orders 1000 \
  --regions 10 \
  --transactions 700 \
  --seed 42 \
  --date-start 2024-01-01 \
  --date-end 2025-12-31
```

### Python API

```python
from src.services.sample_data.generator import SampleDataGenerator, GeneratorConfig

# Configure generation
config = GeneratorConfig(
    num_customers=200,
    num_products=100,
    num_orders=400,
    num_regions=10,
    num_transactions=290,
    seed=42,
    date_range_start=date(2024, 1, 1),
    date_range_end=date(2025, 12, 31),
    output_path=Path("data/default")
)

# Generate dataset
generator = SampleDataGenerator(config)
result = generator.generate()

# Check result
assert result.validation_errors == []
assert result.tables_generated == {
    "regions": 10,
    "customers": 200,
    "products": 100,
    "orders": 400,
    "transactions": 290
}
```

## Input Contract

### GeneratorConfig

| Field | Type | Required | Default | Constraints | Description |
|-------|------|----------|---------|-------------|-------------|
| num_customers | int | No | 200 | >= 1 | Number of customer records |
| num_products | int | No | 100 | >= 1 | Number of product records |
| num_orders | int | No | 400 | >= num_customers | Number of order records |
| num_regions | int | No | 10 | >= 1 | Number of region records |
| num_transactions | int | No | 290 | >= 0 | Number of transaction records |
| seed | int | No | 42 | >= 0 | Random seed for reproducibility |
| date_range_start | date | No | 2024-01-01 | < date_range_end | Earliest order date |
| date_range_end | date | No | 2025-12-31 | > date_range_start, <= today | Latest order date |
| output_path | Path | No | data/default | Must be writable | Output directory |

### Validation Rules

**Pre-generation Validation**:
1. `num_orders >= num_customers` (every customer should have at least a chance of an order)
2. `num_transactions <= num_orders * 10` (max 10 items per order sanity check)
3. `date_range_end <= today` (no future dates)
4. `output_path` must be writable
5. `seed >= 0`

## Output Contract

### Generated Files

```
{output_path}/
├── regions.parquet          # 10 records (or num_regions)
├── customers.parquet        # 200 records (or num_customers)
├── products.parquet         # 100 records (or num_products)
├── orders.parquet           # 400 records (or num_orders)
├── transactions.parquet     # 290 records (or num_transactions)
├── schema.json              # Schema version and metadata
└── DATA_DICTIONARY.md       # Human-readable documentation
```

### GenerationResult

| Field | Type | Description |
|-------|------|-------------|
| config | GeneratorConfig | Configuration used for generation |
| tables_generated | Dict[str, int] | Map of table name to actual record count |
| file_sizes | Dict[str, int] | Map of table name to file size in bytes |
| generation_time_seconds | float | Total generation time |
| validation_errors | List[str] | Errors found during post-generation validation |

**Success Condition**: `len(validation_errors) == 0`

### Post-generation Validation

1. **File Existence**: All 5 Parquet files exist
2. **Record Counts**: Each file contains expected number of records (±1% tolerance)
3. **Referential Integrity**: 
   - All `customers.region_id` exist in `regions.id`
   - All `orders.customer_id` exist in `customers.id`
   - All `transactions.order_id` exist in `orders.id`
   - All `transactions.product_id` exist in `products.id`
4. **Data Types**: All columns match schema (no type mismatches)
5. **Business Rules**:
   - Order totals equal sum of transaction subtotals
   - Transaction subtotals equal quantity × unit_price
   - No NULL values in NOT NULL columns
   - All order dates within specified date range

## Error Handling

### Errors (Exceptions Raised)

| Exception | Condition | User Action |
|-----------|-----------|-------------|
| `ValueError` | Invalid config (e.g., num_orders < num_customers) | Fix config parameters |
| `PermissionError` | Cannot write to output_path | Check directory permissions |
| `OSError` | Disk full or I/O error | Free disk space |

### Warnings (Logged, Not Raised)

| Warning | Condition | Impact |
|---------|-----------|--------|
| "Large dataset may take several minutes" | num_orders > 10,000 | Slow generation |
| "Output directory exists, will overwrite" | output_path already contains .parquet files | Data loss |

## Performance Contract

| Dataset Size | Expected Generation Time | Memory Usage |
|--------------|-------------------------|--------------|
| 1,000 records | < 5 seconds | < 50 MB |
| 10,000 records | < 30 seconds | < 200 MB |
| 100,000 records | < 5 minutes | < 1 GB |

**Note**: Times measured on 2020 MacBook Pro (M1, 16GB RAM)

## Determinism Contract

**Guarantee**: Same `seed` value produces **identical** datasets

```python
# These two calls produce byte-for-byte identical Parquet files
config1 = GeneratorConfig(seed=42, output_path=Path("data/test1"))
SampleDataGenerator(config1).generate()

config2 = GeneratorConfig(seed=42, output_path=Path("data/test2"))
SampleDataGenerator(config2).generate()

# Verify
assert files_are_identical("data/test1/customers.parquet", "data/test2/customers.parquet")
```

**Use Cases**:
- Reproducible tests
- Consistent demos
- Version control (same seed across team members)

## Data Quality Contract

### Realism Guarantees

1. **Names**: Generated via Faker library (realistic first/last names)
2. **Emails**: Format `{first}.{last}@{domain}.com` with valid domains
3. **Dates**: Distributed realistically (higher volume in Q4)
4. **Relationships**: 20% of customers generate 80% of orders (power law)
5. **Product Prices**: Range $5-$2,000, distributed by category
6. **Order Statuses**: 
   - 65% delivered
   - 15% shipped
   - 10% confirmed
   - 5% pending
   - 5% cancelled

### Schema Compliance

Generated Parquet files **must** match PyArrow schema:

```python
regions_schema = pa.schema([
    ('id', pa.int64()),
    ('name', pa.string()),
    ('country', pa.string())
])

customers_schema = pa.schema([
    ('id', pa.int64()),
    ('name', pa.string()),
    ('email', pa.string()),
    ('region_id', pa.int64()),
    ('created_at', pa.timestamp('us'))
])

# ... (similar for other tables)
```

## Examples

### Minimal Usage (Defaults)

```python
from src.services.sample_data.generator import SampleDataGenerator, GeneratorConfig

# Use all defaults
config = GeneratorConfig()
result = SampleDataGenerator(config).generate()

# Result
assert result.tables_generated["customers"] == 200
assert result.validation_errors == []
```

### Large Dataset for Performance Testing

```python
config = GeneratorConfig(
    num_customers=5000,
    num_products=1000,
    num_orders=50000,
    num_regions=50,
    num_transactions=70000,
    output_path=Path("data/large"),
    seed=123
)

result = SampleDataGenerator(config).generate()
print(f"Generated in {result.generation_time_seconds:.1f} seconds")
```

### Custom Date Range

```python
# Generate data for specific time period
config = GeneratorConfig(
    date_range_start=date(2025, 1, 1),
    date_range_end=date(2025, 3, 31),  # Q1 2025 only
    output_path=Path("data/q1-2025")
)

result = SampleDataGenerator(config).generate()
```

## Testing Requirements

### Unit Tests

1. Test all validation rules (invalid configs raise ValueError)
2. Test determinism (same seed → same data)
3. Test referential integrity validation
4. Test business rule validation

### Integration Tests

1. Generate small dataset (10 records per table), verify all files created
2. Load generated dataset with DuckDB, execute sample queries
3. Verify schema compliance with PyArrow
4. Test CLI with various arguments

### Performance Tests

1. Benchmark generation times for 1k, 10k, 100k records
2. Measure memory usage during generation
3. Verify generation time < 30s for 10k records

## Version History

- **1.0.0** (2026-02-03): Initial contract
  - 5 tables (regions, customers, products, orders, transactions)
  - Configurable record counts
  - Deterministic generation with seeds
  - Parquet output format
