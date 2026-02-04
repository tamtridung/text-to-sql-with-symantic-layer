"""Sample data generator for e-commerce dataset."""
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import numpy as np
from faker import Faker

from ...models.sample_data import GeneratorConfig, GenerationResult, SampleDatasetConfig
from ...utils.logger import get_logger

logger = get_logger(__name__)


class SampleDataGenerator:
    """Generate realistic e-commerce sample data with referential integrity."""
    
    def __init__(self, config: GeneratorConfig):
        """
        Initialize generator with configuration.
        
        Args:
            config: Generator configuration
        """
        self.config = config
        self.fake = Faker()
        Faker.seed(config.seed)
        np.random.seed(config.seed)
        
        # Parse date range
        self.date_start = datetime.strptime(config.date_range_start, "%Y-%m-%d")
        self.date_end = datetime.strptime(config.date_range_end, "%Y-%m-%d")
        
        # Storage for generated data
        self.regions_df: pd.DataFrame = None
        self.customers_df: pd.DataFrame = None
        self.products_df: pd.DataFrame = None
        self.orders_df: pd.DataFrame = None
        self.transactions_df: pd.DataFrame = None
    
    def generate_regions(self) -> pd.DataFrame:
        """
        Generate regions table.
        
        Returns:
            DataFrame with regions data
        """
        logger.info(f"Generating {self.config.num_regions} regions...")
        
        # Predefined regions for realistic data
        regions_data = [
            {"id": 1, "name": "US-West", "country": "USA"},
            {"id": 2, "name": "US-East", "country": "USA"},
            {"id": 3, "name": "US-Midwest", "country": "USA"},
            {"id": 4, "name": "US-South", "country": "USA"},
            {"id": 5, "name": "Canada", "country": "CAN"},
            {"id": 6, "name": "UK", "country": "GBR"},
            {"id": 7, "name": "Germany", "country": "DEU"},
            {"id": 8, "name": "France", "country": "FRA"},
            {"id": 9, "name": "Japan", "country": "JPN"},
            {"id": 10, "name": "Australia", "country": "AUS"},
        ]
        
        # Take only the requested number
        regions_data = regions_data[:self.config.num_regions]
        
        self.regions_df = pd.DataFrame(regions_data)
        logger.info(f"✓ Generated {len(self.regions_df)} regions")
        return self.regions_df
    
    def generate_customers(self) -> pd.DataFrame:
        """
        Generate customers table with realistic names and emails.
        
        Returns:
            DataFrame with customers data
        """
        logger.info(f"Generating {self.config.num_customers} customers...")
        
        customers = []
        region_ids = self.regions_df['id'].tolist()
        
        # Distribution: 40% US, 35% Europe, 25% Asia-Pacific
        us_regions = [r for r in region_ids if r <= 4]
        eu_regions = [r for r in region_ids if 5 < r <= 8]
        apac_regions = [r for r in region_ids if r > 8]
        
        for i in range(1, self.config.num_customers + 1):
            # Determine region based on distribution
            rand = np.random.random()
            if rand < 0.40 and us_regions:
                region_id = np.random.choice(us_regions)
            elif rand < 0.75 and eu_regions:
                region_id = np.random.choice(eu_regions)
            elif apac_regions:
                region_id = np.random.choice(apac_regions)
            else:
                region_id = np.random.choice(region_ids)
            
            # Generate realistic name and email
            first_name = self.fake.first_name()
            last_name = self.fake.last_name()
            name = f"{first_name} {last_name}"
            email = f"{first_name.lower()}.{last_name.lower()}@{self.fake.free_email_domain()}"
            
            # Random creation date within range
            days_diff = (self.date_end - self.date_start).days
            random_days = np.random.randint(0, days_diff)
            created_at = self.date_start + timedelta(days=random_days)
            
            customers.append({
                "id": i,
                "name": name,
                "email": email,
                "region_id": region_id,
                "created_at": created_at,
            })
        
        self.customers_df = pd.DataFrame(customers)
        logger.info(f"✓ Generated {len(self.customers_df)} customers")
        return self.customers_df
    
    def generate_products(self) -> pd.DataFrame:
        """
        Generate products table with categories.
        
        Returns:
            DataFrame with products data
        """
        logger.info(f"Generating {self.config.num_products} products...")
        
        categories = {
            "Electronics": 0.30,
            "Clothing": 0.25,
            "Home & Garden": 0.20,
            "Sports": 0.15,
            "Books": 0.10,
        }
        
        products = []
        product_id = 1
        
        for category, proportion in categories.items():
            num_in_category = int(self.config.num_products * proportion)
            
            for _ in range(num_in_category):
                # Price ranges by category
                if category == "Electronics":
                    price = round(np.random.uniform(50, 2000), 2)
                elif category == "Clothing":
                    price = round(np.random.uniform(15, 200), 2)
                elif category == "Home & Garden":
                    price = round(np.random.uniform(10, 500), 2)
                elif category == "Sports":
                    price = round(np.random.uniform(20, 300), 2)
                else:  # Books
                    price = round(np.random.uniform(5, 50), 2)
                
                # Stock quantity with some out-of-stock items
                stock = np.random.choice(
                    [0] + list(range(10, 1001, 10)),
                    p=[0.05] + [0.95/100] * 100
                )
                
                products.append({
                    "id": product_id,
                    "name": f"{category} Item {product_id}",
                    "category": category,
                    "price": price,
                    "stock_quantity": stock,
                })
                product_id += 1
        
        # Fill remaining products if any
        while len(products) < self.config.num_products:
            category = np.random.choice(list(categories.keys()))
            products.append({
                "id": product_id,
                "name": f"{category} Item {product_id}",
                "category": category,
                "price": round(np.random.uniform(10, 200), 2),
                "stock_quantity": np.random.randint(0, 1000),
            })
            product_id += 1
        
        self.products_df = pd.DataFrame(products[:self.config.num_products])
        logger.info(f"✓ Generated {len(self.products_df)} products")
        return self.products_df
    
    def generate_orders(self) -> pd.DataFrame:
        """
        Generate orders table with seasonal patterns and power law distribution.
        
        Returns:
            DataFrame with orders data
        """
        logger.info(f"Generating {self.config.num_orders} orders...")
        
        # Power law: 20% of customers generate 80% of orders
        customer_ids = self.customers_df['id'].tolist()
        num_high_value = int(len(customer_ids) * 0.2)
        high_value_customers = customer_ids[:num_high_value]
        low_value_customers = customer_ids[num_high_value:]
        
        # 80% of orders from high-value customers
        num_high_value_orders = int(self.config.num_orders * 0.8)
        num_low_value_orders = self.config.num_orders - num_high_value_orders
        
        orders = []
        
        # Generate high-value customer orders
        for i in range(num_high_value_orders):
            customer_id = np.random.choice(high_value_customers)
            orders.append(self._create_order(i + 1, customer_id))
        
        # Generate low-value customer orders
        for i in range(num_low_value_orders):
            customer_id = np.random.choice(low_value_customers)
            orders.append(self._create_order(num_high_value_orders + i + 1, customer_id))
        
        self.orders_df = pd.DataFrame(orders)
        logger.info(f"✓ Generated {len(self.orders_df)} orders")
        return self.orders_df
    
    def _create_order(self, order_id: int, customer_id: int) -> Dict:
        """Create a single order with seasonal patterns."""
        # Get customer creation date
        customer = self.customers_df[self.customers_df['id'] == customer_id].iloc[0]
        customer_created = pd.to_datetime(customer['created_at'])
        
        # Order date must be after customer creation
        order_start = max(self.date_start, customer_created)
        days_diff = (self.date_end - order_start).days
        
        if days_diff <= 0:
            days_diff = 1
        
        # Seasonal pattern: Q4 boost (Oct-Dec)
        random_days = np.random.randint(0, days_diff)
        order_date = order_start + timedelta(days=random_days)
        
        # Boost Q4 probability
        if order_date.month in [10, 11, 12]:
            # If in Q4, higher chance to keep this date
            if np.random.random() > 0.3:  # 70% keep Q4 dates
                pass
            else:
                # Regenerate
                random_days = np.random.randint(0, days_diff)
                order_date = order_start + timedelta(days=random_days)
        
        # Status distribution
        status = np.random.choice(
            ['pending', 'confirmed', 'shipped', 'delivered', 'cancelled'],
            p=[0.05, 0.10, 0.15, 0.65, 0.05]
        )
        
        return {
            "id": order_id,
            "customer_id": customer_id,
            "order_date": order_date.date(),
            "status": status,
            "total_amount": 0.0,  # Will be calculated from transactions
        }
    
    def generate_transactions(self) -> pd.DataFrame:
        """
        Generate transactions table and update order totals.
        
        Returns:
            DataFrame with transactions data
        """
        logger.info("Generating transactions...")
        
        transactions = []
        transaction_id = 1
        product_ids = self.products_df['id'].tolist()
        
        # Calculate number of transactions per order
        # 60% single-item, 30% two-item, 10% three+ item
        for order_id in self.orders_df['id']:
            num_items = np.random.choice([1, 2, 3], p=[0.6, 0.3, 0.1])
            
            # Select random products for this order (no duplicates)
            selected_products = np.random.choice(product_ids, size=min(num_items, len(product_ids)), replace=False)
            
            order_total = 0.0
            for product_id in selected_products:
                product = self.products_df[self.products_df['id'] == product_id].iloc[0]
                quantity = np.random.randint(1, 11)  # 1-10 units
                unit_price = float(product['price'])
                subtotal = round(quantity * unit_price, 2)
                order_total += subtotal
                
                transactions.append({
                    "id": transaction_id,
                    "order_id": int(order_id),
                    "product_id": int(product_id),
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "subtotal": subtotal,
                })
                transaction_id += 1
            
            # Update order total
            self.orders_df.loc[self.orders_df['id'] == order_id, 'total_amount'] = round(order_total, 2)
        
        self.transactions_df = pd.DataFrame(transactions)
        logger.info(f"✓ Generated {len(self.transactions_df)} transactions")
        return self.transactions_df
    
    def write_to_parquet(self) -> Dict[str, Path]:
        """
        Write all DataFrames to Parquet files.
        
        Returns:
            Dictionary mapping table names to file paths
        """
        logger.info(f"Writing Parquet files to {self.config.output_dir}...")
        
        # Ensure output directory exists
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        
        file_paths = {}
        tables = {
            "regions": self.regions_df,
            "customers": self.customers_df,
            "products": self.products_df,
            "orders": self.orders_df,
            "transactions": self.transactions_df,
        }
        
        for table_name, df in tables.items():
            file_path = self.config.output_dir / f"{table_name}.parquet"
            
            # Convert datetime columns to proper Arrow types
            if 'created_at' in df.columns:
                df['created_at'] = pd.to_datetime(df['created_at'])
            if 'order_date' in df.columns:
                df['order_date'] = pd.to_datetime(df['order_date'])
            
            # Write with compression
            df.to_parquet(file_path, engine='pyarrow', compression='snappy', index=False)
            file_paths[table_name] = file_path
            logger.info(f"✓ Wrote {file_path} ({len(df)} rows)")
        
        # Write metadata
        self._write_metadata(file_paths)
        
        return file_paths
    
    def _write_metadata(self, file_paths: Dict[str, Path]):
        """Write dataset metadata JSON file."""
        metadata = {
            "name": self.config.output_dir.name,
            "schema_version": "1.0.0",
            "generated_at": datetime.now().isoformat(),
            "seed": self.config.seed,
            "record_counts": {
                "regions": len(self.regions_df),
                "customers": len(self.customers_df),
                "products": len(self.products_df),
                "orders": len(self.orders_df),
                "transactions": len(self.transactions_df),
            },
            "config": {
                "num_customers": self.config.num_customers,
                "num_products": self.config.num_products,
                "num_orders": self.config.num_orders,
                "num_regions": self.config.num_regions,
                "date_range_start": self.config.date_range_start,
                "date_range_end": self.config.date_range_end,
            },
        }
        
        metadata_path = self.config.output_dir / "metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"✓ Wrote {metadata_path}")
    
    def validate_referential_integrity(self) -> List[str]:
        """
        Validate referential integrity constraints.
        
        Returns:
            List of validation errors (empty if all valid)
        """
        errors = []
        
        # Check customers.region_id → regions.id
        invalid_regions = set(self.customers_df['region_id']) - set(self.regions_df['id'])
        if invalid_regions:
            errors.append(f"Invalid region_id in customers: {invalid_regions}")
        
        # Check orders.customer_id → customers.id
        invalid_customers = set(self.orders_df['customer_id']) - set(self.customers_df['id'])
        if invalid_customers:
            errors.append(f"Invalid customer_id in orders: {invalid_customers}")
        
        # Check transactions.order_id → orders.id
        invalid_orders = set(self.transactions_df['order_id']) - set(self.orders_df['id'])
        if invalid_orders:
            errors.append(f"Invalid order_id in transactions: {invalid_orders}")
        
        # Check transactions.product_id → products.id
        invalid_products = set(self.transactions_df['product_id']) - set(self.products_df['id'])
        if invalid_products:
            errors.append(f"Invalid product_id in transactions: {invalid_products}")
        
        return errors
    
    def validate_business_rules(self) -> List[str]:
        """
        Validate business rules and data consistency.
        
        Returns:
            List of validation errors (empty if all valid)
        """
        errors = []
        
        # Check order totals match transaction subtotals
        for _, order in self.orders_df.iterrows():
            order_id = order['id']
            expected_total = order['total_amount']
            
            order_transactions = self.transactions_df[self.transactions_df['order_id'] == order_id]
            actual_total = round(order_transactions['subtotal'].sum(), 2)
            
            if abs(expected_total - actual_total) > 0.01:  # Allow 1 cent rounding error
                errors.append(
                    f"Order {order_id} total mismatch: expected {expected_total}, got {actual_total}"
                )
        
        # Check transaction subtotals
        for _, txn in self.transactions_df.iterrows():
            expected_subtotal = round(txn['quantity'] * txn['unit_price'], 2)
            if abs(txn['subtotal'] - expected_subtotal) > 0.01:
                errors.append(
                    f"Transaction {txn['id']} subtotal mismatch: "
                    f"expected {expected_subtotal}, got {txn['subtotal']}"
                )
        
        # Check order dates are after customer creation
        for _, order in self.orders_df.iterrows():
            customer = self.customers_df[self.customers_df['id'] == order['customer_id']].iloc[0]
            if pd.to_datetime(order['order_date']) < pd.to_datetime(customer['created_at']):
                errors.append(
                    f"Order {order['id']} date before customer {order['customer_id']} creation"
                )
        
        return errors
    
    def generate_all(self) -> GenerationResult:
        """
        Generate complete dataset with validation.
        
        Returns:
            GenerationResult with success status and metadata
        """
        start_time = datetime.now()
        logger.info("Starting sample data generation...")
        
        try:
            # Generate all tables
            self.generate_regions()
            self.generate_customers()
            self.generate_products()
            self.generate_orders()
            self.generate_transactions()
            
            # Validate data
            validation_errors = []
            validation_errors.extend(self.validate_referential_integrity())
            validation_errors.extend(self.validate_business_rules())
            
            if validation_errors:
                logger.error(f"Validation failed with {len(validation_errors)} errors")
                for error in validation_errors:
                    logger.error(f"  - {error}")
                
                return GenerationResult(
                    success=False,
                    dataset_config=None,
                    file_paths={},
                    file_sizes_bytes={},
                    generation_time_seconds=0,
                    validation_errors=validation_errors,
                )
            
            # Write to Parquet
            file_paths = self.write_to_parquet()
            
            # Calculate file sizes
            file_sizes = {
                name: path.stat().st_size
                for name, path in file_paths.items()
            }
            
            # Create dataset config
            dataset_config = SampleDatasetConfig(
                name=self.config.output_dir.name,
                path=self.config.output_dir,
                record_counts={
                    "regions": len(self.regions_df),
                    "customers": len(self.customers_df),
                    "products": len(self.products_df),
                    "orders": len(self.orders_df),
                    "transactions": len(self.transactions_df),
                },
                schema_version="1.0.0",
                generated_at=datetime.now(),
                seed=self.config.seed,
                description=f"E-commerce sample dataset with {self.config.num_customers} customers",
            )
            
            generation_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"✓ Sample data generation complete in {generation_time:.2f}s")
            logger.info(f"  Total size: {sum(file_sizes.values()) / (1024*1024):.2f} MB")
            
            return GenerationResult(
                success=True,
                dataset_config=dataset_config,
                file_paths=file_paths,
                file_sizes_bytes=file_sizes,
                generation_time_seconds=generation_time,
                validation_errors=[],
            )
            
        except Exception as e:
            logger.error(f"Sample data generation failed: {e}", exc_info=True)
            return GenerationResult(
                success=False,
                dataset_config=None,
                file_paths={},
                file_sizes_bytes={},
                generation_time_seconds=(datetime.now() - start_time).total_seconds(),
                validation_errors=[str(e)],
            )
