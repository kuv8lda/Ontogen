"""Rolling correlation monitor for detecting dynamics degradation."""
from collections import deque
from typing import Optional, Dict, List, Tuple
import math


class CorrelationMonitor:
    """Monitor rolling correlations between key metrics."""
    
    def __init__(self, window_size: int = 50, alert_threshold: float = 0.3):
        """Initialize correlation monitor.
        
        Args:
            window_size: Number of samples for rolling window
            alert_threshold: Minimum delta to trigger alert
        """
        self.window_size = max(10, window_size)
        self.alert_threshold = abs(alert_threshold)
        
        # Rolling windows for each metric
        self._novelty = deque(maxlen=self.window_size)
        self._curiosity = deque(maxlen=self.window_size)
        self._surprise = deque(maxlen=self.window_size)
        self._valence = deque(maxlen=self.window_size)
        
        # Last computed correlations
        self._last_corr: Dict[str, Optional[float]] = {
            'novelty_curiosity': None,
            'surprise_valence': None
        }
        
        # Alert state
        self._alerts_emitted = 0
    
    def update(self, novelty: Optional[float] = None, curiosity: Optional[float] = None,
               surprise: Optional[float] = None, valence: Optional[float] = None) -> Dict:
        """Update windows and compute correlations.
        
        Returns:
            Dict with current correlations and any alerts
        """
        # Update windows
        if novelty is not None:
            self._novelty.append(float(novelty))
        if curiosity is not None:
            self._curiosity.append(float(curiosity))
        if surprise is not None:
            self._surprise.append(float(surprise))
        if valence is not None:
            self._valence.append(float(valence))
        
        result = {'correlations': {}, 'alerts': []}
        
        # Compute correlations if enough data
        if len(self._novelty) >= 10 and len(self._curiosity) >= 10:
            corr = self._compute_correlation(list(self._novelty), list(self._curiosity))
            result['correlations']['novelty_curiosity'] = corr
            
            # Check for delta alert
            if self._last_corr['novelty_curiosity'] is not None:
                delta = abs(corr - self._last_corr['novelty_curiosity'])
                if delta > self.alert_threshold:
                    result['alerts'].append({
                        'pair': 'novelty_curiosity',
                        'old_corr': self._last_corr['novelty_curiosity'],
                        'new_corr': corr,
                        'delta': delta
                    })
                    self._alerts_emitted += 1
            
            self._last_corr['novelty_curiosity'] = corr
        
        if len(self._surprise) >= 10 and len(self._valence) >= 10:
            corr = self._compute_correlation(list(self._surprise), list(self._valence))
            result['correlations']['surprise_valence'] = corr
            
            if self._last_corr['surprise_valence'] is not None:
                delta = abs(corr - self._last_corr['surprise_valence'])
                if delta > self.alert_threshold:
                    result['alerts'].append({
                        'pair': 'surprise_valence',
                        'old_corr': self._last_corr['surprise_valence'],
                        'new_corr': corr,
                        'delta': delta
                    })
                    self._alerts_emitted += 1
            
            self._last_corr['surprise_valence'] = corr
        
        return result
    
    def _compute_correlation(self, x: List[float], y: List[float]) -> float:
        """Compute Pearson correlation coefficient."""
        n = min(len(x), len(y))
        if n < 2:
            return 0.0
        
        # Truncate to same length
        x = x[-n:]
        y = y[-n:]
        
        # Compute means
        mean_x = sum(x) / n
        mean_y = sum(y) / n
        
        # Compute covariance and standard deviations
        cov = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n)) / n
        std_x = math.sqrt(sum((xi - mean_x) ** 2 for xi in x) / n)
        std_y = math.sqrt(sum((yi - mean_y) ** 2 for yi in y) / n)
        
        # Avoid division by zero
        if std_x < 1e-9 or std_y < 1e-9:
            return 0.0
        
        corr = cov / (std_x * std_y)
        return max(-1.0, min(1.0, corr))  # Clamp to [-1, 1]
    
    def get_stats(self) -> Dict:
        """Get current statistics."""
        return {
            'window_size': self.window_size,
            'samples': {
                'novelty': len(self._novelty),
                'curiosity': len(self._curiosity),
                'surprise': len(self._surprise),
                'valence': len(self._valence)
            },
            'last_correlations': dict(self._last_corr),
            'alerts_emitted': self._alerts_emitted
        }
