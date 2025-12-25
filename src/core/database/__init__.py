"""
Database Integration Module for Datastorm FMCG Forecasting
=========================================================

This module provides database connectivity and data management for the FMCG
demand forecasting project, including Neo4j graph database integration.
"""

from .neo4j_manager import Neo4jManager
from .neo4j_queries import Neo4jQueries

__all__ = ['Neo4jManager', 'Neo4jQueries']