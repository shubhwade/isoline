"""Public, supported Python API."""

from __future__ import annotations

from isoline.core.dcf import DCFResult
from isoline.core.errors import (
    InvalidTickerError,
    IsolineError,
    NoDataError,
    ProviderUnavailableError,
    RateLimitError,
)
from isoline.core.result import CompareResult, ScanResult, StatementLine, StatementsResult
from isoline.core.reverse import ReverseDCFResult
from isoline.core.scanner import IsolineScanner
from isoline.core.universe import PeerResult, peers
from isoline.sdk.reconciler import compare, compare_to_dataframe, reverse, scan, statements, value

__all__ = [
    "CompareResult",
    "DCFResult",
    "ReverseDCFResult",
    "reverse",
    "peers",
    "PeerResult",
    "StatementLine",
    "StatementsResult",
    "InvalidTickerError",
    "NoDataError",
    "ProviderUnavailableError",
    "RateLimitError",
    "ScanResult",
    "IsolineError",
    "IsolineScanner",
    "compare",
    "compare_to_dataframe",
    "scan",
    "statements",
    "value",
]
