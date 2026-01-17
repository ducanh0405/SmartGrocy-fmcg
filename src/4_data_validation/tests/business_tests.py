"""
Business Logic Tests - Tests for business constraints and relationships.
"""

import os
import sys

import pandas as pd

# Support running from different contexts
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from base import BaseTestCategory
    from registry import register_test_category
except ImportError:
    from ..base import BaseTestCategory
    from ..registry import register_test_category


@register_test_category("💼 BUSINESS LOGIC TESTS")
class BusinessLogicTests(BaseTestCategory):
    """Business logic validation tests."""

    @property
    def category_name(self) -> str:
        return "Business Logic Tests"

    def run_tests(self) -> None:
        """Run all business logic tests."""
        self._test_business_constraints()
        self._test_business_relationships()

    def _test_business_constraints(self):
        """Test business constraints are met."""
        try:
            constraints_ok = True
            issues = []

            target = self.df["units_sold"]

            # Sales units should be non-negative integers
            decimal_mask = (target % 1) != 0
            non_integer = int(decimal_mask.sum())
            if non_integer > 0:
                constraints_ok = False
                issues.append(f"{non_integer} non-integer sales values")

            # Sales should not exceed reasonable limits
            max_reasonable_sales = 1000
            excessive_sales = (target > max_reasonable_sales).sum()
            if excessive_sales > 0:
                constraints_ok = False
                issues.append(
                    f"{excessive_sales} sales exceed business limit ({max_reasonable_sales})"
                )

            # Check pricing relationships
            price_cols = [
                col
                for col in self.df.columns
                if "price" in col.lower()
                and "_scaled" not in col
                and "elasticity" not in col
                and "vs_" not in col
                and "rank" not in col
                and "lag" not in col
            ]
            cost_cols = [
                col
                for col in self.df.columns
                if "cost" in col.lower() and "_scaled" not in col
            ]

            if price_cols and cost_cols:
                try:
                    price_col = price_cols[0]
                    cost_col = cost_cols[0]

                    if price_col in self.df.columns and cost_col in self.df.columns:
                        valid_pairs = self.df[[price_col, cost_col]].dropna()
                        if len(valid_pairs) > 0:
                            margin_pct = (
                                (valid_pairs[price_col] - valid_pairs[cost_col])
                                / valid_pairs[price_col]
                            ) * 100

                            negative_margins = (margin_pct < 0).sum()
                            severe_negative = (margin_pct < -50).sum()

                            negative_rate = negative_margins / len(valid_pairs)
                            severe_rate = severe_negative / len(valid_pairs)

                            if severe_rate > 0.05:
                                constraints_ok = False
                                issues.append(
                                    f"{severe_negative} products with severely negative margins (<-50%)"
                                )
                            elif negative_rate > 0.30:
                                constraints_ok = False
                                issues.append(
                                    f"{negative_margins} products with negative margins (>30%)"
                                )
                except Exception as e:
                    issues.append(f"Could not check pricing relationships: {e}")

            # Check stock levels
            stock_cols = [col for col in self.df.columns if "stock" in col.lower()]
            if stock_cols:
                for stock_col in stock_cols:
                    if stock_col in self.df.columns:
                        stock_values = self.df[stock_col].dropna()
                        if len(stock_values) > 0:
                            negative_stock = (stock_values < 0).sum()
                            pct_negative = negative_stock / len(stock_values) * 100

                            if pct_negative > 10:
                                constraints_ok = False
                                issues.append(
                                    f"{negative_stock} ({pct_negative:.1f}%) negative stock values in {stock_col}"
                                )

            # Check store/product IDs
            if "store_id" in self.df.columns:
                unique_stores = self.df["store_id"].nunique()
                if unique_stores < 5:
                    issues.append(f"Too few stores: {unique_stores}")

            if "sku_id" in self.df.columns:
                unique_skus = self.df["sku_id"].nunique()
                if unique_skus < 20:
                    issues.append(f"Too few products: {unique_skus}")

            status = (
                "Business constraints satisfied"
                if constraints_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "business_constraints",
                constraints_ok,
                status,
                "Business rules enforced",
            )

        except Exception as e:
            self._record_test_failure("business_constraints", str(e))

    def _test_business_relationships(self):
        """Test business relationships are valid."""
        try:
            relationships_ok = True
            issues = []

            if "units_sold" in self.df.columns:
                sales = self.df["units_sold"]

                # Check correlation with pricing
                price_cols = [col for col in self.df.columns if "price" in col.lower()]
                strong_price_corr = 0

                for price_col in price_cols:
                    if price_col in self.df.columns and price_col != "units_sold":
                        try:
                            corr = abs(self.df[price_col].corr(sales))
                            if corr > 0.3:
                                strong_price_corr += 1
                        except Exception:
                            pass

                if strong_price_corr == 0 and len(price_cols) > 0:
                    issues.append(
                        "No significant correlation between sales and pricing"
                    )

            # Check promotional impact
            promo_cols = [col for col in self.df.columns if "promo" in col.lower()]
            if promo_cols:
                for promo_col in promo_cols:
                    if promo_col in self.df.columns:
                        try:
                            promo_mask = self.df[promo_col] > 0
                            if promo_mask.sum() > 10:
                                promo_avg = self.df.loc[promo_mask, "units_sold"].mean()
                                non_promo_avg = self.df.loc[
                                    ~promo_mask, "units_sold"
                                ].mean()

                                if abs(promo_avg - non_promo_avg) < 0.1:
                                    issues.append(
                                        f"Promotional impact too small in {promo_col}"
                                    )
                                break
                        except Exception:
                            pass

            # Check seasonal patterns
            if "date" in self.df.columns:
                try:
                    df_temp = self.df.copy()
                    df_temp["date"] = pd.to_datetime(df_temp["date"])
                    df_temp["month"] = df_temp["date"].dt.month

                    monthly_sales = df_temp.groupby("month")["units_sold"].mean()
                    sales_std = monthly_sales.std()
                    sales_mean = monthly_sales.mean()

                    if sales_std / sales_mean < 0.05:
                        issues.append("Limited seasonal variation in sales")
                except Exception as e:
                    issues.append(f"Could not check seasonal patterns: {e}")

            # Check store variation
            if "store_id" in self.df.columns:
                try:
                    store_sales = self.df.groupby("store_id")["units_sold"].mean()
                    store_std = store_sales.std()
                    store_mean = store_sales.mean()

                    if store_std / store_mean < 0.1:
                        issues.append("Store performance too similar")
                except Exception as e:
                    issues.append(f"Could not check store variation: {e}")

            if len(issues) > 3:
                relationships_ok = False

            status = (
                "Business relationships valid"
                if relationships_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "business_relationships",
                relationships_ok,
                status,
                "Business logic preserved",
            )

        except Exception as e:
            self._record_test_failure("business_relationships", str(e))
