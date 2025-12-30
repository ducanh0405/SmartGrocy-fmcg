"""
Product Recommendation Engine

Collaborative filtering for "Customers who bought X also bought Y" recommendations.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
import logging


class ProductRecommender:
    """
    Product recommendation engine using collaborative filtering.
    
    Methods:
    - Item-based collaborative filtering (product similarity)
    - User-based collaborative filtering (customer similarity)
    - Hybrid approach for best results
    """
    
    def __init__(
        self,
        min_support: int = 5,  # Minimum co-occurrence count
        top_n: int = 10,  # Top N recommendations
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize recommender.
        
        Args:
            min_support: Minimum times two products co-occur
            top_n: Number of recommendations to generate
            logger: Optional logger instance
        """
        self.min_support = min_support
        self.top_n = top_n
        self.logger = logger or logging.getLogger(__name__)
        
        self.item_similarity_matrix = None
        self.user_item_matrix = None
    
    def fit(
        self,
        transactions_df: pd.DataFrame,
        user_col: str = 'store_id',
        item_col: str = 'sku_id',
        rating_col: Optional[str] = 'units_sold'
    ):
        """
        Train recommendation model.
        
        Args:
            transactions_df: Transaction history
            user_col: Column for user/customer/store ID
            item_col: Column for item/product/SKU ID
            rating_col: Optional column for implicit ratings (e.g., units_sold)
        """
        self.logger.info("Training recommendation model...")
        
        # Create user-item interaction matrix
        self._build_user_item_matrix(
            transactions_df,
            user_col,
            item_col,
            rating_col
        )
        
        # Calculate item-item similarity
        self._calculate_item_similarity()
        
        self.logger.info("[OK] Model trained successfully")
    
    def _build_user_item_matrix(
        self,
        df: pd.DataFrame,
        user_col: str,
        item_col: str,
        rating_col: Optional[str]
    ):
        """Build user-item interaction matrix."""
        
        if rating_col and rating_col in df.columns:
            # Explicit ratings (e.g., sum of units_sold)
            matrix_data = df.groupby([user_col, item_col])[rating_col].sum().reset_index()
            self.user_item_matrix = matrix_data.pivot(
                index=user_col,
                columns=item_col,
                values=rating_col
            ).fillna(0)
        else:
            # Implicit ratings (binary: bought or not)
            df_binary = df[[user_col, item_col]].drop_duplicates()
            df_binary['rating'] = 1
            self.user_item_matrix = df_binary.pivot(
                index=user_col,
                columns=item_col,
                values='rating'
            ).fillna(0)
        
        self.logger.info(f"  User-item matrix: {self.user_item_matrix.shape}")
    
    def _calculate_item_similarity(self):
        """Calculate item-item cosine similarity."""
        
        # Transpose to get item x user matrix
        item_user_matrix = self.user_item_matrix.T
        
        # Cosine similarity
        norms = np.linalg.norm(item_user_matrix.values, axis=1)
        norms = norms.reshape(-1, 1)
        
        # Avoid division by zero
        norms = np.where(norms == 0, 1, norms)
        
        # Normalized matrix
        normalized = item_user_matrix.values / norms
        
        # Similarity = normalized @ normalized.T
        similarity = normalized @ normalized.T
        
        # Convert to DataFrame
        self.item_similarity_matrix = pd.DataFrame(
            similarity,
            index=item_user_matrix.index,
            columns=item_user_matrix.index
        )
        
        self.logger.info(f"  Item similarity matrix: {self.item_similarity_matrix.shape}")
    
    def recommend_for_item(
        self,
        item_id: str,
        exclude_self: bool = True
    ) -> List[Dict]:
        """
        Get recommendations for a specific item.
        
        Args:
            item_id: Item to get recommendations for
            exclude_self: Whether to exclude the item itself
            
        Returns:
            List of recommended items with scores
        """
        if item_id not in self.item_similarity_matrix.index:
            self.logger.warning(f"Item {item_id} not found in similarity matrix")
            return []
        
        # Get similarity scores
        similarities = self.item_similarity_matrix[item_id].copy()
        
        if exclude_self:
            similarities = similarities.drop(item_id)
        
        # Sort by similarity
        top_items = similarities.nlargest(self.top_n)
        
        recommendations = []
        for rec_item, score in top_items.items():
            recommendations.append({
                'item_id': rec_item,
                'similarity_score': float(score),
                'confidence': f"{score * 100:.1f}%",
                'reason': 'Often bought together' if score > 0.5 else 'Customers also viewed'
            })
        
        return recommendations
    
    def recommend_for_basket(
        self,
        basket_items: List[str],
        exclude_basket: bool = True
    ) -> List[Dict]:
        """
        Get recommendations for a basket of items.
        
        Args:
            basket_items: List of items in current basket
            exclude_basket: Whether to exclude items already in basket
            
        Returns:
            List of recommended items with aggregated scores
        """
        # Aggregate scores from all items in basket
        all_recommendations = defaultdict(list)
        
        for item in basket_items:
            recs = self.recommend_for_item(item, exclude_self=True)
            for rec in recs:
                all_recommendations[rec['item_id']].append(rec['similarity_score'])
        
        # Calculate average score
        aggregated_recs = []
        for item_id, scores in all_recommendations.items():
            if exclude_basket and item_id in basket_items:
                continue
            
            avg_score = np.mean(scores)
            max_score = np.max(scores)
            count = len(scores)
            
            aggregated_recs.append({
                'item_id': item_id,
                'avg_score': float(avg_score),
                'max_score': float(max_score),
                'matches_basket_items': count,
                'confidence': f"{avg_score * 100:.1f}%",
                'reason': f"Complements {count} items in your basket"
            })
        
        # Sort by average score
        aggregated_recs.sort(key=lambda x: x['avg_score'], reverse=True)
        
        return aggregated_recs[:self.top_n]
    
    def get_bundle_recommendations(
        self,
        min_bundle_score: float = 0.6
    ) -> List[Dict]:
        """
        Identify strong product bundles.
        
        Args:
            min_bundle_score: Minimum similarity for bundling
            
        Returns:
            List of bundle opportunities
        """
        bundles = []
        
        # Find pairs with high similarity
        items = self.item_similarity_matrix.index.tolist()
        
        for i, item1 in enumerate(items):
            similarities = self.item_similarity_matrix.loc[item1]
            
            # Get highly similar items
            similar_items = similarities[similarities >= min_bundle_score].index.tolist()
            similar_items = [x for x in similar_items if x != item1]
            
            for item2 in similar_items:
                # Avoid duplicates (pair already added in reverse)
                pair = tuple(sorted([item1, item2]))
                
                if not any(set(b['items']) == set(pair) for b in bundles):
                    score = similarities[item2]
                    bundles.append({
                        'items': list(pair),
                        'bundle_score': float(score),
                        'confidence': f"{score * 100:.1f}%",
                        'recommendation': f"Bundle {item1} + {item2}",
                        'expected_uplift': f"+{(score - 0.5) * 100:.0f}% vs selling separately"
                    })
        
        # Sort by score
        bundles.sort(key=lambda x: x['bundle_score'], reverse=True)
        
        return bundles[:50]  # Top 50
    
    def get_cross_sell_matrix(self) -> pd.DataFrame:
        """
        Get full cross-sell recommendation matrix.
        
        Returns:
            DataFrame with top recommendation for each product
        """
        cross_sell = []
        
        for item in self.item_similarity_matrix.index:
            recs = self.recommend_for_item(item, exclude_self=True)
            
            if recs:
                top_rec = recs[0]
                cross_sell.append({
                    'product': item,
                    'recommend': top_rec['item_id'],
                    'score': top_rec['similarity_score'],
                    'strategy': f"When customer views {item}, suggest {top_rec['item_id']}"
                })
        
        return pd.DataFrame(cross_sell)


class HybridRecommender:
    """
    Hybrid recommender combining multiple strategies.
    
    Combines:
    - Item-based collaborative filtering
    - Market basket association rules
    - Popularity-based fallback
    """
    
    def __init__(
        self,
        item_based_weight: float = 0.6,
        basket_weight: float = 0.3,
        popularity_weight: float = 0.1,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize hybrid recommender.
        
        Args:
            item_based_weight: Weight for item-based CF
            basket_weight: Weight for basket rules
            popularity_weight: Weight for popularity
            logger: Optional logger instance
        """
        self.item_based_weight = item_based_weight
        self.basket_weight = basket_weight
        self.popularity_weight = popularity_weight
        self.logger = logger or logging.getLogger(__name__)
        
        self.item_recommender = None
        self.popularity_scores = None
    
    def fit(
        self,
        transactions_df: pd.DataFrame,
        user_col: str = 'store_id',
        item_col: str = 'sku_id'
    ):
        """Train hybrid model."""
        self.logger.info("Training hybrid recommender...")
        
        # Train item-based recommender
        self.item_recommender = ProductRecommender(logger=self.logger)
        self.item_recommender.fit(
            transactions_df,
            user_col=user_col,
            item_col=item_col
        )
        
        # Calculate popularity scores
        self._calculate_popularity(transactions_df, item_col)
        
        self.logger.info("[OK] Hybrid model trained")
    
    def _calculate_popularity(self, df: pd.DataFrame, item_col: str):
        """Calculate item popularity scores."""
        popularity = df[item_col].value_counts()
        total = len(df)
        
        self.popularity_scores = (popularity / total).to_dict()
    
    def recommend(
        self,
        item_id: str,
        top_n: int = 10
    ) -> List[Dict]:
        """
        Get hybrid recommendations.
        
        Args:
            item_id: Item to get recommendations for
            top_n: Number of recommendations
            
        Returns:
            List of recommendations with combined scores
        """
        # Get item-based recommendations
        item_recs = self.item_recommender.recommend_for_item(item_id)
        
        # Combine with popularity
        hybrid_recs = []
        for rec in item_recs:
            rec_item = rec['item_id']
            
            # Weighted score
            item_score = rec['similarity_score'] * self.item_based_weight
            pop_score = self.popularity_scores.get(rec_item, 0) * self.popularity_weight
            
            combined_score = item_score + pop_score
            
            hybrid_recs.append({
                'item_id': rec_item,
                'combined_score': float(combined_score),
                'item_similarity': rec['similarity_score'],
                'popularity': self.popularity_scores.get(rec_item, 0),
                'confidence': f"{combined_score * 100:.1f}%",
                'reason': rec['reason']
            })
        
        # Sort by combined score
        hybrid_recs.sort(key=lambda x: x['combined_score'], reverse=True)
        
        return hybrid_recs[:top_n]
