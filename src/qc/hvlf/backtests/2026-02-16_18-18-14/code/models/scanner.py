"""
Scanner Framework Models

Defines scanner categories, types, definitions, and results for HVLF screening.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from AlgorithmImports import Symbol


class ScannerCategory(Enum):
    """Market cap categories for scanner targeting."""

    NANO = "Nano"           # $0.001-$0.50, 50K vol - sub-penny/ultra low
    MICRO = "Micro"         # $0.50-$2.00, 75K vol - classic penny
    SMALL_CAP = "SmallCap"  # $2.00-$10.00, 100K vol - low-priced small caps
    MID_CAP = "MidCap"      # $10.00-$50.00, 200K vol - medium-priced
    LARGE_CAP = "LargeCap"  # $50.00-$200.00, 300K vol - established
    MEGA_CAP = "MegaCap"    # $200.00-$5000.00, 500K vol - blue chip
    ALL_PENNY = "AllPenny"  # $0.001-$5.00, 50K vol - combined penny
    GROWTH = "Growth"       # $5.00-$100.00, 150K vol - growth sweet spot
    BLUE_CHIP = "BlueChip"  # $50.00-$5000.00, 400K vol - institutional
    ALL = "All"             # $1.00-$5000.00, 100K vol - full market


class ScannerType(Enum):
    """Types of market scanners."""

    TOP_GAINERS = "TopGainers"           # Top percent gainers
    TOP_LOSERS = "TopLosers"             # Top percent losers
    MOST_ACTIVE = "MostActive"           # Most active by volume
    HOT_BY_VOLUME = "HotByVolume"        # Unusual volume activity
    HOT_BY_PRICE = "HotByPrice"          # Unusual price movement
    HOT_BY_PRICE_RANGE = "HotByPriceRange"  # Price range expansion
    TOP_VOLUME_RATE = "TopVolumeRate"    # Highest volume rate of change
    GAIN_SINCE_OPEN = "GainSinceOpen"    # Top gainers from open
    LOSS_SINCE_OPEN = "LossSinceOpen"    # Top losers from open
    HIGH_OPEN_GAP = "HighOpenGap"        # Gap up from previous close
    LOW_OPEN_GAP = "LowOpenGap"          # Gap down from previous close

    @property
    def is_short_scanner(self) -> bool:
        """Return True if this scanner identifies short candidates."""
        return self in {
            ScannerType.TOP_LOSERS,
            ScannerType.LOSS_SINCE_OPEN,
            ScannerType.LOW_OPEN_GAP,
        }


@dataclass
class CategoryInfo:
    """Configuration for a scanner category."""

    category: ScannerCategory
    min_price: float
    max_price: float
    min_volume: int
    description: str


# Category configurations with price/volume thresholds
CATEGORY_CONFIG: Dict[ScannerCategory, CategoryInfo] = {
    ScannerCategory.NANO: CategoryInfo(
        ScannerCategory.NANO, 0.001, 0.50, 50000,
        "Sub-penny & ultra low price stocks"
    ),
    ScannerCategory.MICRO: CategoryInfo(
        ScannerCategory.MICRO, 0.50, 2.00, 75000,
        "Classic penny stocks"
    ),
    ScannerCategory.SMALL_CAP: CategoryInfo(
        ScannerCategory.SMALL_CAP, 2.00, 10.00, 100000,
        "Low-priced small caps"
    ),
    ScannerCategory.MID_CAP: CategoryInfo(
        ScannerCategory.MID_CAP, 10.00, 50.00, 200000,
        "Medium-priced stocks"
    ),
    ScannerCategory.LARGE_CAP: CategoryInfo(
        ScannerCategory.LARGE_CAP, 50.00, 200.00, 300000,
        "Higher-priced established stocks"
    ),
    ScannerCategory.MEGA_CAP: CategoryInfo(
        ScannerCategory.MEGA_CAP, 200.00, 5000.00, 500000,
        "Premium blue chip stocks"
    ),
    ScannerCategory.ALL_PENNY: CategoryInfo(
        ScannerCategory.ALL_PENNY, 0.001, 5.00, 50000,
        "Combined Nano + Micro + low SmallCap"
    ),
    ScannerCategory.GROWTH: CategoryInfo(
        ScannerCategory.GROWTH, 5.00, 100.00, 150000,
        "Small + Mid Cap growth sweet spot"
    ),
    ScannerCategory.BLUE_CHIP: CategoryInfo(
        ScannerCategory.BLUE_CHIP, 50.00, 5000.00, 400000,
        "Combined Large + Mega Cap"
    ),
    ScannerCategory.ALL: CategoryInfo(
        ScannerCategory.ALL, 1.00, 5000.00, 100000,
        "Full market coverage"
    ),
}


@dataclass
class ScannerDefinition:
    """Definition of a specific scanner configuration."""

    name: str
    scanner_type: ScannerType
    category: ScannerCategory
    min_price: float
    max_price: float
    min_volume: int
    max_results: int = 50
    enabled: bool = True

    @classmethod
    def from_category(
        cls,
        category: ScannerCategory,
        scanner_type: ScannerType,
        max_results: int = 50
    ) -> "ScannerDefinition":
        """Create scanner definition from category and type."""
        config = CATEGORY_CONFIG[category]
        return cls(
            name=f"{category.value}-{scanner_type.value}",
            scanner_type=scanner_type,
            category=category,
            min_price=config.min_price,
            max_price=config.max_price,
            min_volume=config.min_volume,
            max_results=max_results,
        )

    @classmethod
    def get_hvlf_scanners(cls) -> List["ScannerDefinition"]:
        """Get scanners optimized for HVLF strategy (SmallCap + Micro)."""
        hvlf_categories = [ScannerCategory.MICRO, ScannerCategory.SMALL_CAP]
        hvlf_types = [
            ScannerType.TOP_GAINERS,
            ScannerType.TOP_LOSERS,
            ScannerType.HOT_BY_VOLUME,
            ScannerType.TOP_VOLUME_RATE,
            ScannerType.GAIN_SINCE_OPEN,
            ScannerType.LOSS_SINCE_OPEN,
            ScannerType.HIGH_OPEN_GAP,
            ScannerType.LOW_OPEN_GAP,
        ]
        return [
            cls.from_category(cat, typ)
            for cat in hvlf_categories
            for typ in hvlf_types
        ]

    @property
    def is_short_scanner(self) -> bool:
        """Return True if this scanner identifies short candidates."""
        return self.scanner_type.is_short_scanner


@dataclass
class ScannerResult:
    """Result from a scanner execution."""

    symbol: Symbol
    scanner_name: str
    category: ScannerCategory
    scanner_type: ScannerType
    rank: int  # Position in scanner results (1-based)
    percent_change: float  # Price change %
    volume: int  # Current volume
    relative_volume: float  # Volume vs average
    price: float  # Current price
    scanned_at: datetime

    @property
    def is_top_result(self) -> bool:
        """Check if this is a top-10 result."""
        return self.rank <= 10

    @property
    def is_short_candidate(self) -> bool:
        """Check if this result is from a short scanner."""
        return self.scanner_type.is_short_scanner


__all__ = [
    "ScannerCategory",
    "ScannerType",
    "CategoryInfo",
    "CATEGORY_CONFIG",
    "ScannerDefinition",
    "ScannerResult",
]
