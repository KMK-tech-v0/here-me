"""
RFO (Reason for Outage) text normalization module.
This module implements the exp_detect_improved.py functionality for fuzzy matching and standardization.
"""
import pandas as pd
import re
import difflib
from typing import Dict, List, Tuple, Union, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class Priority(Enum):
    """Enumeration for RFO priority levels."""
    CRITICAL_IMPACT = "Critical Impact"
    MODERATE_IMPACT = "Moderate Impact"
    MINOR_IMPACT = "Minor Impact"
    CONTEXTUAL_FACTOR = "Contextual Factor"

@dataclass
class RFOEntry:
    """Data class representing an RFO entry."""
    code: str
    root_caused: str
    priority: Priority
    normalized_root_caused: str

class RFODetector:
    """Class for detecting and standardizing RFO expressions."""
    
    # Comprehensive RFO data - canonical list of known RFOs
    _RFO_DATA = [
        ("RFO001", "Grid Outage", "Critical Impact"),
        ("RFO002", "DG, Controller Fault", "Critical Impact"),
        ("RFO003", "DG, Fuel Shortage", "Critical Impact"),
        ("RFO004", "DG, Abnormal", "Moderate Impact"),
        ("RFO005", "DG, Night Time Restriction", "Moderate Impact"),
        ("RFO006", "DG, Air Lock", "Moderate Impact"),
        ("RFO007", "DG, Governor", "Moderate Impact"),
        ("RFO008", "DG, high temp", "Moderate Impact"),
        ("RFO009", "DG, power cables", "Moderate Impact"),
        ("RFO010", "DG, Stater Battery", "Moderate Impact"),
        ("RFO011", "ATS Related Error", "Critical Impact"),
        ("RFO012", "FLOOD ALARM", "Critical Impact"),
        ("RFO013", "Fiber Cut Access", "Critical Impact"),
        ("RFO014", "Fiber Cut Access (YDB)", "Critical Impact"),
        ("RFO015", "FIBER CUT BB", "Critical Impact"),
        ("RFO016", "Vsat congestion", "Moderate Impact"),
        ("RFO017", "MW SERVICE CONGESTION", "Moderate Impact"),
        ("RFO018", "PTN HUNG", "Moderate Impact"),
        ("RFO019", "SFP MODULE", "Minor Impact"),
        ("RFO020", "Hub Site Impact", "Critical Impact"),
        ("RFO021", "Power Supply Failure", "Critical Impact"),
        ("RFO022", "Battery Backup Failure", "Critical Impact"),
        ("RFO023", "Cooling System Failure", "Moderate Impact"),
        ("RFO024", "Network Equipment Failure", "Critical Impact"),
        ("RFO025", "Transmission Link Down", "Critical Impact"),
        ("RFO026", "Site Access Issue", "Minor Impact"),
        ("RFO027", "Environmental Issue", "Moderate Impact"),
        ("RFO028", "Maintenance Activity", "Minor Impact"),
        ("RFO029", "Configuration Error", "Moderate Impact"),
        ("RFO030", "Software Bug", "Moderate Impact"),
        ("RFO031", "Hardware Replacement", "Minor Impact"),
        ("RFO032", "Planned Outage", "Minor Impact"),
        ("RFO033", "Third Party Issue", "Moderate Impact"),
        ("RFO034", "Weather Related", "Moderate Impact"),
        ("RFO035", "Security Issue", "Critical Impact"),
        ("RFO036", "Capacity Issue", "Moderate Impact"),
        ("RFO037", "Performance Degradation", "Minor Impact"),
        ("RFO038", "Monitoring System Issue", "Minor Impact"),
        ("RFO039", "Documentation Issue", "Minor Impact"),
        ("RFO040", "Training Required", "Minor Impact")
    ]
    
    def __init__(self):
        self.rfo_entries: List[RFOEntry] = self._parse_rfo_data()
        self.new_rfos: List[str] = []  # Track new RFOs added during processing
        
    @staticmethod
    def _normalize_text(text: str) -> str:
        """Normalize text for comparison."""
        if not text:
            return ""
        text = str(text).lower()
        # Remove content in parentheses
        text = re.sub(r'\s*\([^)]*\)\s*', '', text)
        # Remove special characters except alphanumeric and spaces
        text = re.sub(r'[^a-z0-9\s]', '', text)
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _parse_rfo_data(self) -> List[RFOEntry]:
        """Parse the RFO data into structured entries."""
        rfo_entries = []
        for code, root_caused, priority_str in self._RFO_DATA:
            try:
                priority = Priority(priority_str)
            except ValueError:
                priority = Priority.MODERATE_IMPACT
            
            normalized_root_caused = self._normalize_text(root_caused)
            rfo_entries.append(RFOEntry(code, root_caused, priority, normalized_root_caused))
        
        return rfo_entries

    def detect_rfo_expression(self, expression_word: str, fuzzy_threshold: float = 0.8) -> Union[Tuple[str, str], str]:
        """Detect RFO using exact, fuzzy, and substring matching."""
        if not expression_word or not str(expression_word).strip():
            return "Empty expression provided"
            
        normalized_expression = self._normalize_text(expression_word)
        
        # Matching strategies in order of priority
        for strategy in [
            self._find_exact_match, 
            lambda x: self._find_fuzzy_match(x, fuzzy_threshold),
            self._find_substring_match
        ]:
            match = strategy(normalized_expression)
            if match:
                return match
        
        # If no match found, add as new RFO
        new_rfo_code = f"RFO{len(self.rfo_entries) + len(self.new_rfos) + 1:03d}"
        self.new_rfos.append(expression_word)
        logger.info(f"New RFO detected: {expression_word} -> {new_rfo_code}")
        
        return f"NEW:{expression_word}"

    def _find_exact_match(self, normalized_expression: str) -> Optional[Tuple[str, str]]:
        """Find exact match in RFO entries."""
        for rfo in self.rfo_entries:
            if normalized_expression == rfo.normalized_root_caused:
                return (rfo.code, rfo.root_caused)
        return None

    def _find_fuzzy_match(self, normalized_expression: str, threshold: float) -> Optional[Tuple[str, str]]:
        """Find fuzzy match using sequence matching."""
        best_match, highest_similarity = None, 0.0
        for rfo in self.rfo_entries:
            similarity = difflib.SequenceMatcher(
                None, normalized_expression, rfo.normalized_root_caused
            ).ratio()
            if similarity >= threshold and similarity > highest_similarity:
                highest_similarity, best_match = similarity, (rfo.code, rfo.root_caused)
        return best_match

    def _find_substring_match(self, normalized_expression: str) -> Optional[Tuple[str, str]]:
        """Find substring match in RFO entries."""
        for rfo in self.rfo_entries:
            if (normalized_expression in rfo.normalized_root_caused or 
                rfo.normalized_root_caused in normalized_expression):
                return (rfo.code, rfo.root_caused)
        return None

    def get_new_rfos(self) -> List[str]:
        """Get list of new RFOs detected during processing."""
        return self.new_rfos.copy()

    def add_rfo_to_canonical(self, rfo_text: str, priority: str = "Moderate Impact") -> str:
        """Add a new RFO to the canonical list."""
        new_code = f"RFO{len(self.rfo_entries) + 1:03d}"
        try:
            priority_enum = Priority(priority)
        except ValueError:
            priority_enum = Priority.MODERATE_IMPACT
        
        normalized = self._normalize_text(rfo_text)
        new_entry = RFOEntry(new_code, rfo_text, priority_enum, normalized)
        self.rfo_entries.append(new_entry)
        
        logger.info(f"Added new RFO to canonical list: {new_code} - {rfo_text}")
        return new_code

def update_std_rfo(df: pd.DataFrame) -> pd.DataFrame:
    """First normalization step - pattern matching for common RFO patterns."""
    df = df.copy()
    
    def map_rfo(value):
        """Map RFO values using pattern matching."""
        if pd.isna(value):
            return "Unknown"
            
        val = str(value).strip()
        
        # Ordered pattern matching based on normalization.txt
        patterns = [
            (r'^ATS', 'ATS Related Error'),
            (r'^DG, con', 'DG, Controller Fault'),
            (r'^DG.*REStri', 'DG, Night Time Restriction'),
            (r'^dg.*abn', 'DG, Abnormal'),
            (r'^DG.*CONTROL', 'DG, Controller Fault'),
            (r'^FLOOD', 'FLOOD ALARM'),
            (r'air lock', 'DG, Air Lock'),
            (r'gove', 'DG, Governor'),
            (r'high tem', 'DG, high temp'),
            (r'^DG, powe.*cabl', 'DG, power cables'),
            (r'start.*bat', 'DG, Stater Battery'),
            (r'^fiber cable was', 'Fiber Cut Access'),
            (r'fiber.*access.*ydb', 'Fiber Cut Access (YDB)'),
            (r'fiber.*access', 'Fiber Cut Access'),
            (r'^grid', 'Grid Outage'),
            (r'^vsat.*gest', 'Vsat congestion'),
            (r'fuel.*age', 'DG, Fuel Shortage'),
            (r'DWDM', 'FIBER CUT BB'),
            (r'^MW.*CON', 'MW SERVICE CONGESTION'),
            (r'^PTN', 'PTN HUNG'),
            (r'^SFP', 'SFP MODULE'),
        ]
        
        # Handle hub site patterns
        hub_patterns = [
            (r'^uplink.*SGG|^upln.*sgg', r'SGG\d{5}'),
            (r'^port down.*SGG|^upln.*sgg', r'SGG\d{5}'),
            (r'^uplink.*KCN|^upln.*kcn', r'KCN\d{5}'),
            (r'^port down.*KCN|^upln.*kcn', r'KCN\d{5}')
        ]
        
        # Check hub site patterns first
        for pattern, site_pattern in hub_patterns:
            if re.search(pattern, val, re.IGNORECASE):
                site_match = re.search(site_pattern, val, re.IGNORECASE)
                if site_match:
                    return f"hub site impact {site_match.group(0)}"
        
        # Check regular patterns
        for pattern, replacement in patterns:
            if re.search(pattern, val, re.IGNORECASE):
                return replacement
                
        return val
    
    df['Std_RFO'] = df['Std_RFO'].apply(map_rfo)
    return df

def process_hub_site(df: pd.DataFrame) -> pd.DataFrame:
    """Process hub site relationships and build chain of impacts."""
    df = df.copy()
    detector = RFODetector()
    
    def extract_chain(site_id, date, seen=None):
        """Extract chain of hub site impacts."""
        if seen is None:
            seen = set()
        
        # Find matching records for this site and date
        matches = df[(df['Site_ID'].str.upper().str.strip() == str(site_id).upper().strip()) & 
                    (df['Date'] == date)]
        chain_parts = []

        for _, row in matches.iterrows():
            std_rfo = str(row['Std_RFO']).strip().lower()
            if std_rfo.startswith(("hub site", "hub site impact")):
                if std_rfo in seen:
                    continue
                seen.add(std_rfo)

                # Extract hub reference
                hub_ref = row['Std_RFO'][9:17].strip() if len(row['Std_RFO']) > 17 else ""
                if hub_ref:
                    chain_parts.append(hub_ref)

                    # Recursively process hub site impacts
                    if std_rfo.startswith("hub site impact"):
                        chain_parts.extend(extract_chain(hub_ref, date, seen))
            else:
                # Standardize the final RFO in the chain
                standardized = detector.detect_rfo_expression(row['Std_RFO'])
                if isinstance(standardized, tuple):
                    chain_parts.append(standardized[1])
                else:
                    chain_parts.append(row['Std_RFO'])

        return chain_parts

    # Process hub site chains
    df['Hub_Site_Chain'] = df.apply(
        lambda row: " → ".join(extract_chain(row['Site_ID'], row['Date']))
        if str(row['Std_RFO']).lower().startswith(("hub site", "hub site impact"))
        else (detector.detect_rfo_expression(row['Std_RFO'])[1] 
              if isinstance(detector.detect_rfo_expression(row['Std_RFO']), tuple)
              else row['Std_RFO']),
        axis=1
    )
    
    return df

def normalize_wo_file(df: pd.DataFrame) -> pd.DataFrame:
    """
    Complete WO file normalization pipeline:
    1. Initial pattern-based RFO standardization
    2. Hub site relationship processing
    3. Final RFO standardization using comprehensive detector
    """
    logger.info(f"Starting RFO normalization for {len(df)} records")
    
    # Step 1: Initial pattern matching
    df = update_std_rfo(df)
    logger.info("Completed initial pattern matching")
    
    # Step 2: Process hub site relationships
    df = process_hub_site(df)
    logger.info("Completed hub site processing")
    
    # Step 3: Final standardization of all RFOs
    detector = RFODetector()
    df['Final_RFO'] = df['Std_RFO'].apply(
        lambda x: detector.detect_rfo_expression(x)[1] 
        if isinstance(detector.detect_rfo_expression(x), tuple) 
        else x
    )
    
    # Log new RFOs detected
    new_rfos = detector.get_new_rfos()
    if new_rfos:
        logger.info(f"Detected {len(new_rfos)} new RFOs: {new_rfos}")
    
    logger.info("Completed final RFO standardization")
    return df

def clean_text_columns(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """Clean text columns by stripping whitespace and handling nulls."""
    df = df.copy()
    
    for col in columns:
        if col in df.columns:
            # Strip whitespace and replace empty strings with None
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace(['', 'nan', 'None', 'NULL'], None)
            
            # Replace common synonyms
            if col == 'Auto_Recovered':
                df[col] = df[col].replace({
                    'Yes': 'Y', 'yes': 'Y', 'YES': 'Y',
                    'No': 'N', 'no': 'N', 'NO': 'N'
                })
    
    return df

def generate_rfo_report(detector: RFODetector) -> dict:
    """Generate a report of RFO normalization results."""
    return {
        'total_canonical_rfos': len(detector.rfo_entries),
        'new_rfos_detected': len(detector.get_new_rfos()),
        'new_rfo_list': detector.get_new_rfos(),
        'canonical_rfo_summary': [
            {'code': rfo.code, 'description': rfo.root_caused, 'priority': rfo.priority.value}
            for rfo in detector.rfo_entries[:10]  # First 10 for summary
        ]
    }

if __name__ == "__main__":
    # Test the RFO detector
    detector = RFODetector()
    
    test_cases = [
        "ATS failure detected",
        "DG controller issue",
        "grid power outage",
        "fiber cable was cut",
        "uplink SGG12345 down",
        "some unknown issue"
    ]
    
    print("🔍 Testing RFO Detection:")
    for test_case in test_cases:
        result = detector.detect_rfo_expression(test_case)
        print(f"  '{test_case}' -> {result}")
    
    print(f"\n📊 New RFOs detected: {detector.get_new_rfos()}")