import math
import os
from collections import Counter


def calculate_entropy(file_path: str) -> float:
    """
    Calculate Shannon entropy of a file's byte content.
    
    Shannon entropy measures randomness. Encrypted/compressed files
    have high entropy (close to 8.0), while plain text files have low entropy.
    
    Returns entropy value between 0.0 and 8.0
    """
    try:
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return 0.0

        # Read up to 1MB for performance on large files
        max_bytes = 1024 * 1024
        with open(file_path, "rb") as f:
            data = f.read(max_bytes)

        if not data:
            return 0.0

        byte_counts = Counter(data)
        total_bytes = len(data)

        entropy = 0.0
        for count in byte_counts.values():
            probability = count / total_bytes
            if probability > 0:
                entropy -= probability * math.log2(probability)

        return round(entropy, 4)

    except PermissionError:
        return -1.0  # Can't read file
    except IsADirectoryError:
        return -1.0
    except Exception:
        return -1.0


def classify_entropy(entropy: float, threshold: float = 4.5) -> str:
    """
    Classify entropy value as Safe, Suspicious, or Unknown.
    """
    if entropy < 0:
        return "Unknown"
    elif entropy >= threshold:
        return "Suspicious"
    else:
        return "Safe"
