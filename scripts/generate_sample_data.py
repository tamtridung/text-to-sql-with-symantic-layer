#!/usr/bin/env python3
"""
Sample data generation CLI script.

Usage:
    python scripts/generate_sample_data.py --output-dir data/default --seed 42
"""

import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.sample_data import GeneratorConfig
from src.services.sample_data.generator import SampleDataGenerator


def main():
    """Main entry point for sample data generation CLI."""
    parser = argparse.ArgumentParser(
        description="Generate sample e-commerce data for Text-to-SQL application"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/default",
        help="Output directory for Parquet files (default: data/default)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for deterministic generation (default: 42)",
    )
    parser.add_argument(
        "--customers",
        type=int,
        default=200,
        help="Number of customers to generate (default: 200)",
    )
    parser.add_argument(
        "--orders",
        type=int,
        default=400,
        help="Number of orders to generate (default: 400)",
    )
    parser.add_argument(
        "--products",
        type=int,
        default=100,
        help="Number of products to generate (default: 100)",
    )
    parser.add_argument(
        "--regions",
        type=int,
        default=10,
        help="Number of regions to generate (default: 10)",
    )
    parser.add_argument(
        "--date-start",
        type=str,
        default="2024-01-01",
        help="Start date for generated data (default: 2024-01-01)",
    )
    parser.add_argument(
        "--date-end",
        type=str,
        default="2025-12-31",
        help="End date for generated data (default: 2025-12-31)",
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("Sample Data Generator")
    print("=" * 60)
    
    # Create generator config
    try:
        config = GeneratorConfig(
            num_customers=args.customers,
            num_products=args.products,
            num_orders=args.orders,
            num_regions=args.regions,
            seed=args.seed,
            date_range_start=args.date_start,
            date_range_end=args.date_end,
            output_dir=Path(args.output_dir),
        )
        
        print(f"\nConfiguration:")
        print(f"  Output directory: {config.output_dir}")
        print(f"  Customers: {config.num_customers}")
        print(f"  Products: {config.num_products}")
        print(f"  Orders: {config.num_orders}")
        print(f"  Regions: {config.num_regions}")
        print(f"  Date range: {config.date_range_start} to {config.date_range_end}")
        print(f"  Random seed: {config.seed}")
        print()
        
        # Generate data
        generator = SampleDataGenerator(config)
        result = generator.generate_all()
        
        # Report results
        print("=" * 60)
        if result.success:
            print("✓ SUCCESS: Sample data generation complete")
            print(f"\nDataset: {result.dataset_config.name}")
            print(f"Location: {result.dataset_config.path}")
            print(f"Total size: {result.total_size_mb:.2f} MB")
            print(f"Generation time: {result.generation_time_seconds:.2f}s")
            print(f"\nRecord counts:")
            for table, count in result.dataset_config.record_counts.items():
                print(f"  {table}: {count:,}")
            
            if result.warnings:
                print(f"\nWarnings:")
                for warning in result.warnings:
                    print(f"  ⚠ {warning}")
            
            return 0
        else:
            print("✗ FAILED: Sample data generation failed")
            print(f"\nErrors:")
            for error in result.validation_errors:
                print(f"  ✗ {error}")
            return 1
            
    except ValueError as e:
        print(f"\n✗ Configuration error: {e}")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
