"""
Catalyst Classifier

Classifies news catalysts and SEC filings by type and impact.
"""

import re
from typing import Tuple

from models.news import CatalystType


class CatalystClassifier:
    """
    Classifies news items by catalyst type.

    Detects SEC filings, earnings announcements, FDA approvals,
    and other market-moving events.
    """

    # Catalyst patterns with (regex, catalyst_type, confidence)
    CATALYST_PATTERNS = [
        # SEC Filings
        (r'\b8-?k\b', CatalystType.UNKNOWN, 0.9),  # 8-K filing (general)
        (r'\bs-?3\b', CatalystType.OFFERING, 0.9),  # S-3 shelf registration
        (r'\bs-?1\b', CatalystType.OFFERING, 0.8),  # S-1 IPO filing
        (r'\bsec\s+filing\b', CatalystType.UNKNOWN, 0.7),
        (r'\bsec\s+investigation\b', CatalystType.SEC_INVESTIGATION, 0.95),
        (r'\bsec\s+probe\b', CatalystType.SEC_INVESTIGATION, 0.9),
        (r'\bsec\s+charges\b', CatalystType.SEC_INVESTIGATION, 0.95),

        # Earnings
        (r'\bearnings\b', CatalystType.EARNINGS, 0.8),
        (r'\bquarterly\s+results\b', CatalystType.EARNINGS, 0.85),
        (r'\bq[1-4]\s+results\b', CatalystType.EARNINGS, 0.9),
        (r'\beps\b', CatalystType.EARNINGS, 0.7),
        (r'\brevenue\s+report\b', CatalystType.EARNINGS, 0.8),

        # FDA/Biotech
        (r'\bfda\s+approval\b', CatalystType.FDA_APPROVAL, 0.95),
        (r'\bfda\s+approves\b', CatalystType.FDA_APPROVAL, 0.95),
        (r'\bfda\s+clears\b', CatalystType.FDA_APPROVAL, 0.9),
        (r'\bfda\s+accepts\b', CatalystType.FDA_APPROVAL, 0.85),
        (r'\bpdufa\b', CatalystType.FDA_APPROVAL, 0.8),
        (r'\bnda\s+approval\b', CatalystType.FDA_APPROVAL, 0.9),
        (r'\bbla\s+approval\b', CatalystType.FDA_APPROVAL, 0.9),

        # Contracts/Partnerships
        (r'\bcontract\s+win\b', CatalystType.CONTRACT_WIN, 0.9),
        (r'\bawarded\s+contract\b', CatalystType.CONTRACT_WIN, 0.9),
        (r'\bwins\s+contract\b', CatalystType.CONTRACT_WIN, 0.9),
        (r'\bgovernment\s+contract\b', CatalystType.CONTRACT_WIN, 0.85),
        (r'\bpartnership\b', CatalystType.PARTNERSHIP, 0.7),
        (r'\bstrategic\s+alliance\b', CatalystType.PARTNERSHIP, 0.8),
        (r'\bjoint\s+venture\b', CatalystType.PARTNERSHIP, 0.8),
        (r'\bcollaboration\b', CatalystType.PARTNERSHIP, 0.6),

        # M&A
        (r'\bacquisition\b', CatalystType.MERGER_ACQUISITION, 0.8),
        (r'\bacquires\b', CatalystType.MERGER_ACQUISITION, 0.85),
        (r'\bto\s+acquire\b', CatalystType.MERGER_ACQUISITION, 0.85),
        (r'\bmerger\b', CatalystType.MERGER_ACQUISITION, 0.85),
        (r'\bmerge\b', CatalystType.MERGER_ACQUISITION, 0.8),
        (r'\bbuyout\b', CatalystType.MERGER_ACQUISITION, 0.85),
        (r'\btakeover\b', CatalystType.MERGER_ACQUISITION, 0.85),

        # Dilution/Offerings
        (r'\boffering\b', CatalystType.OFFERING, 0.7),
        (r'\bsecondary\s+offering\b', CatalystType.OFFERING, 0.9),
        (r'\bshelf\s+offering\b', CatalystType.OFFERING, 0.85),
        (r'\bdirect\s+offering\b', CatalystType.OFFERING, 0.85),
        (r'\bdilution\b', CatalystType.OFFERING, 0.8),
        (r'\bdilutive\b', CatalystType.OFFERING, 0.8),
        (r'\bstock\s+issuance\b', CatalystType.OFFERING, 0.75),
        (r'\braises\s+capital\b', CatalystType.OFFERING, 0.7),

        # Legal
        (r'\blawsuit\b', CatalystType.LEGAL, 0.8),
        (r'\bsued\b', CatalystType.LEGAL, 0.85),
        (r'\blitigation\b', CatalystType.LEGAL, 0.8),
        (r'\bsettlement\b', CatalystType.LEGAL, 0.75),
        (r'\bclass\s+action\b', CatalystType.LEGAL, 0.9),

        # Insider Trading
        (r'\binsider\s+trading\b', CatalystType.INSIDER_TRADING, 0.95),
        (r'\binsider\s+buying\b', CatalystType.INSIDER_TRADING, 0.8),
        (r'\binsider\s+selling\b', CatalystType.INSIDER_TRADING, 0.8),

        # Product
        (r'\bproduct\s+launch\b', CatalystType.PRODUCT_LAUNCH, 0.85),
        (r'\blaunches\s+product\b', CatalystType.PRODUCT_LAUNCH, 0.85),
        (r'\bnew\s+product\b', CatalystType.PRODUCT_LAUNCH, 0.7),

        # Analyst
        (r'\bupgrade[sd]?\b', CatalystType.ANALYST_UPGRADE, 0.8),
        (r'\bdowngrade[sd]?\b', CatalystType.ANALYST_DOWNGRADE, 0.8),
        (r'\binitiates\s+coverage\b', CatalystType.UNKNOWN, 0.6),
        (r'\bprice\s+target\b', CatalystType.UNKNOWN, 0.5),

        # Bankruptcy
        (r'\bbankruptcy\b', CatalystType.BANKRUPTCY, 0.95),
        (r'\bchapter\s+11\b', CatalystType.BANKRUPTCY, 0.95),
        (r'\bchapter\s+7\b', CatalystType.BANKRUPTCY, 0.95),
        (r'\bdefault\b', CatalystType.BANKRUPTCY, 0.7),
    ]

    def __init__(self):
        """Initialize the catalyst classifier."""
        # Compile regex patterns
        self._patterns = [
            (re.compile(pattern, re.IGNORECASE), catalyst_type, confidence)
            for pattern, catalyst_type, confidence in self.CATALYST_PATTERNS
        ]

    def classify(self, headline: str, source: str = "") -> Tuple[CatalystType, float]:
        """
        Classify news catalyst type.

        Args:
            headline: News headline text
            source: News source (e.g., "SEC", "Tiingo")

        Returns:
            Tuple of (catalyst_type, confidence)
        """
        if not headline:
            return CatalystType.UNKNOWN, 0.0

        text = headline.lower()

        # Check if it's an SEC filing
        is_sec = source.upper() == "SEC" or "sec" in text

        best_match = (CatalystType.UNKNOWN, 0.0)

        for pattern, catalyst_type, base_confidence in self._patterns:
            if pattern.search(text):
                # Boost confidence for SEC source
                confidence = base_confidence
                if is_sec and catalyst_type in {
                    CatalystType.OFFERING,
                    CatalystType.SEC_INVESTIGATION,
                }:
                    confidence = min(1.0, confidence + 0.1)

                if confidence > best_match[1]:
                    best_match = (catalyst_type, confidence)

        return best_match

    def is_sec_filing(self, headline: str, source: str = "") -> bool:
        """Check if news item is an SEC filing."""
        if source.upper() == "SEC":
            return True

        text = headline.lower()
        sec_patterns = [r'\b8-?k\b', r'\bs-?[13]\b', r'\bsec\s+filing\b', r'\bform\s+\d']
        return any(re.search(p, text) for p in sec_patterns)

    def is_dilutive(self, headline: str) -> bool:
        """Check if news indicates dilution."""
        catalyst_type, confidence = self.classify(headline)
        return catalyst_type == CatalystType.OFFERING and confidence > 0.6

    def get_impact(self, catalyst_type: CatalystType) -> str:
        """
        Get impact assessment for catalyst type.

        Returns:
            "positive", "negative", or "neutral"
        """
        if catalyst_type.is_positive:
            return "positive"
        elif catalyst_type.is_negative:
            return "negative"
        return "neutral"


__all__ = ["CatalystClassifier"]
