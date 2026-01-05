"""File Validator - validate data file formats."""
from pathlib import Path
from typing import List, Tuple


class FileValidator:
    """Validate data files before loading."""
    
    REQUIRED_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]
    
    def validate_csv(self, filepath: str) -> Tuple[bool, List[str]]:
        """Validate CSV file format.
        
        Returns:
            Tuple of (is_valid, list of errors)
        """
        errors = []
        path = Path(filepath)
        
        if not path.exists():
            errors.append(f"File not found: {filepath}")
            return False, errors
        
        if path.suffix.lower() != ".csv":
            errors.append(f"Expected CSV file, got: {path.suffix}")
        
        # Add more validation as needed
        return len(errors) == 0, errors
