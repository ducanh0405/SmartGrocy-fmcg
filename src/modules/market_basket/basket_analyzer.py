"""
Market Basket Analysis Module

Discover product affinity and bundling opportunities using association rules.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
import logging
from itertools import combinations


class MarketBasketAnalyzer:
    """
    Market Basket Analysis using Apriori algorithm.
    
    Discovers:
    - Frequent itemsets (products often bought together)
    - Association rules (if X → then Y)
    - Product affinities (lift, confidence)
    """
    
    def __init__(
        self,
        min_support: float = 0.01,  # 1% minimum support
        min_confidence: float = 0.3,  # 30% minimum confidence
        min_lift: float = 1.2,  # 1.2x lift threshold
       logger: Optional[logging.Logger] = None
    ):
        """
        Initialize Market Basket Analyzer.
        
        Args:
            min_support: Minimum support threshold (0-1)
            min_confidence: Minimum confidence threshold (0-1)
            min_lift: Minimum lift threshold (>1.0)
            logger: Optional logger instance
        """
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.min_lift = min_lift
        self.logger = logger or logging.getLogger(__name__)
    
    def analyze_transactions(
        self,
        transactions_df: pd.DataFrame,
        transaction_id_col: str = 'transaction_id',
        item_col: str = 'sku_id'
    ) -> Dict:
        """
        Perform market basket analysis on transaction data.
        
        Args:
            transactions_df: DataFrame with transactions
            transaction_id_col: Column name for transaction ID
            item_col: Column name for items/SKUs
            
        Returns:
            Dictionary with frequent itemsets and association rules
        """
        self.logger.info("Starting Market Basket Analysis...")
        
        # Convert to basket format
        baskets = self._create_baskets(
            transactions_df,
            transaction_id_col,
            item_col
        )
        
        self.logger.info(f"Analyzing {len(baskets)} baskets...")
        
        # Find frequent itemsets
        frequent_itemsets = self._find_frequent_itemsets(baskets)
        
        # Generate association rules
        rules = self._generate_association_rules(
            frequent_itemsets,
            len(baskets)
        )
        
        # Calculate affinities
        affinities = self._calculate_product_affinities(rules)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            rules,
            affinities
        )
        
        results = {
            'summary': {
                'total_baskets': len(baskets),
                'unique_items': len(set(item for basket in baskets for item in basket)),
                'frequent_itemsets': len(frequent_itemsets),
                'association_rules': len(rules),
                'bundling_opportunities': len(recommendations['bundles'])
            },
            'frequent_itemsets': frequent_itemsets,
            'association_rules': sorted(rules, key=lambda x: x['lift'], reverse=True),
            'product_affinities': affinities,
            'recommendations': recommendations
        }
        
        self.logger.info(f"[OK] Found {len(rules)} association rules")
        
        return results
    
    def _create_baskets(
        self,
        df: pd.DataFrame,
        transaction_col: str,
        item_col: str
    ) -> List[set]:
        """Convert transaction data to basket format."""
        baskets = []
        for txn_id, group in df.groupby(transaction_col):
            basket = set(group[item_col].tolist())
            if len(basket) > 1:  # Only multi-item baskets
                baskets.append(basket)
        
        return baskets
    
    def _find_frequent_itemsets(
        self,
        baskets: List[set],
        max_size: int = 3
    ) -> List[Dict]:
        """
        Find frequent itemsets using Apriori algorithm.
        
        Args:
            baskets: List of transaction baskets
            max_size: Maximum itemset size to consider
            
        Returns:
            List of frequent itemsets with support
        """
        num_baskets = len(baskets)
        frequent_itemsets = []
        
        # Count single items
        item_counts = defaultdict(int)
        for basket in baskets:
            for item in basket:
                item_counts[item] += 1
        
        # Frequent 1-itemsets
        frequent_1 = {
            frozenset([item]): count
            for item, count in item_counts.items()
            if count / num_baskets >= self.min_support
        }
        
        for itemset, count in frequent_1.items():
            frequent_itemsets.append({
                'itemset': list(itemset),
                'support': count / num_baskets,
                'count': count
            })
        
        # Generate larger itemsets
        current_frequent = set(frequent_1.keys())
        
        for size in range(2, max_size + 1):
            # Generate candidates
            candidates = self._generate_candidates(current_frequent, size)
            
            # Count candidates
            candidate_counts = defaultdict(int)
            for basket in baskets:
                for candidate in candidates:
                    if candidate.issubset(basket):
                        candidate_counts[candidate] += 1
            
            # Filter by min_support
            next_frequent = {}
            for candidate, count in candidate_counts.items():
                support = count / num_baskets
                if support >= self.min_support:
                    next_frequent[candidate] = count
                    frequent_itemsets.append({
                        'itemset': list(candidate),
                        'support': support,
                        'count': count
                    })
            
            if not next_frequent:
                break
            
            current_frequent = set(next_frequent.keys())
        
        return frequent_itemsets
    
    def _generate_candidates(
        self,
        current_frequent: set,
        size: int
    ) -> List[frozenset]:
        """Generate candidate itemsets of given size."""
        # Get all items
        items = set()
        for itemset in current_frequent:
            items.update(itemset)
        
        # Generate combinations
        candidates = [
            frozenset(combo)
            for combo in combinations(sorted(items), size)
        ]
        
        return candidates
    
    def _generate_association_rules(
        self,
        frequent_itemsets: List[Dict],
        num_baskets: int
    ) -> List[Dict]:
        """Generate association rules from frequent itemsets."""
        rules = []
        
        # Only consider itemsets of size >= 2
        multi_itemsets = [
            fs for fs in frequent_itemsets
            if len(fs['itemset']) >= 2
        ]
        
        # Create lookup for support
        support_lookup = {
            frozenset(fs['itemset']): fs['support']
            for fs in frequent_itemsets
        }
        
        for itemset_dict in multi_itemsets:
            itemset = frozenset(itemset_dict['itemset'])
            itemset_support = itemset_dict['support']
            
            # Generate all non-empty subsets as antecedents
            items = list(itemset)
            for i in range(1, len(items)):
                for antecedent_items in combinations(items, i):
                    antecedent = frozenset(antecedent_items)
                    consequent = itemset - antecedent
                    
                    if not consequent:
                        continue
                    
                    # Calculate metrics
                    antecedent_support = support_lookup.get(antecedent, 0)
                    
                    if antecedent_support > 0:
                        confidence = itemset_support / antecedent_support
                        
                        # Calculate lift
                        consequent_support = support_lookup.get(consequent, 0)
                        if consequent_support > 0:
                            lift = confidence / consequent_support
                        else:
                            lift = 0
                        
                        # Filter rules
                        if (confidence >= self.min_confidence and
                            lift >= self.min_lift):
                            
                            rules.append({
                                'antecedent': list(antecedent),
                                'consequent': list(consequent),
                                'support': itemset_support,
                                'confidence': confidence,
                                'lift': lift,
                                'rule_strength': confidence * lift  # Combined score
                            })
        
        return rules
    
    def _calculate_product_affinities(
        self,
        rules: List[Dict]
    ) -> Dict[str, List[Dict]]:
        """Calculate product-to-product affinities."""
        affinities = defaultdict(list)
        
        for rule in rules:
            # For single-item antecedents
            if len(rule['antecedent']) == 1:
                product = rule['antecedent'][0]
                
                for related in rule['consequent']:
                    affinities[product].append({
                        'related_product': related,
                        'confidence': rule['confidence'],
                        'lift': rule['lift'],
                        'strength': rule['rule_strength']
                    })
        
        # Sort by strength
        for product in affinities:
            affinities[product].sort(
                key=lambda x: x['strength'],
                reverse=True
            )
        
        return dict(affinities)
    
    def _generate_recommendations(
        self,
        rules: List[Dict],
        affinities: Dict
    ) -> Dict:
        """Generate actionable recommendations."""
        
        # Bundle opportunities
        bundles = []
        for rule in rules:
            if rule['lift'] > 2.0 and rule['confidence'] > 0.5:
                bundles.append({
                    'bundle': rule['antecedent'] + rule['consequent'],
                    'lift': rule['lift'],
                    'confidence': rule['confidence'],
                    'support': rule['support'],
                    'recommendation': f"Bundle {' + '.join(rule['antecedent'])} with {' + '.join(rule['consequent'])}",
                    'expected_uplift': f"+{(rule['lift'] - 1) * 100:.0f}% vs random"
                })
        
        bundles.sort(key=lambda x: x['lift'], reverse=True)
        
        # Cross-sell opportunities
        cross_sell = []
        for product, related in affinities.items():
            if related:
                top_3 = related[:3]
                cross_sell.append({
                    'product': product,
                    'recommend': [r['related_product'] for r in top_3],
                    'avg_lift': np.mean([r['lift'] for r in top_3]),
                    'strategy': f"When customer views {product}, suggest: {', '.join([r['related_product'] for r in top_3])}"
                })
        
        cross_sell.sort(key=lambda x: x['avg_lift'], reverse=True)
        
        return {
            'bundles': bundles[:20],  # Top 20
            'cross_sell': cross_sell[:50],  # Top 50
            'layout_suggestions': self._generate_layout_suggestions(affinities)
        }
    
    def _generate_layout_suggestions(
        self,
        affinities: Dict
    ) -> List[Dict]:
        """Generate shelf layout suggestions."""
        suggestions = []
        
        # Find strong bidirectional affinities (place near each other)
        processed = set()
        
        for product1, related1 in affinities.items():
            for rel in related1[:5]:  # Top 5 related
                product2 = rel['related_product']
                
                if product2 in affinities:
                    # Check if bidirectional
                    related2 = affinities[product2]
                    for rel2 in related2[:5]:
                        if rel2['related_product'] == product1:
                            pair = tuple(sorted([product1, product2]))
                            if pair not in processed:
                                processed.add(pair)
                                suggestions.append({
                                    'products': list(pair),
                                    'affinity_strength': (rel['strength'] + rel2['strength']) / 2,
                                    'recommendation': f"Place {product1} and {product2} near each other on shelf"
                                })
        
        suggestions.sort(key=lambda x: x['affinity_strength'], reverse=True)
        
        return suggestions[:15]  # Top 15
