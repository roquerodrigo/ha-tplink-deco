"""Parsers that turn what the library returns into models."""

from .client_parser import parse_clients, parse_connected_macs
from .node_parser import parse_nodes
from .performance_parser import parse_performance

__all__ = [
    "parse_clients",
    "parse_connected_macs",
    "parse_nodes",
    "parse_performance",
]
