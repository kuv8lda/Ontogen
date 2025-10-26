"""Integration helper for CorrelationMonitor in OntogenSystem."""
import os
from typing import Optional
from .correlation_monitor import CorrelationMonitor


def maybe_init_correlation_monitor() -> Optional[CorrelationMonitor]:
    """Initialize CorrelationMonitor if enabled via ENV flag.
    
    Returns:
        CorrelationMonitor instance or None if disabled
    """
    enabled = os.getenv('ONT_CORRELATION_MONITOR_ENABLE', '0') in ('1', 'true', 'True')
    if not enabled:
        return None
    
    try:
        window_size = int(os.getenv('ONT_CORRELATION_WINDOW_SIZE', '50'))
        alert_threshold = float(os.getenv('ONT_CORRELATION_ALERT_THRESHOLD', '0.3'))
        return CorrelationMonitor(window_size=window_size, alert_threshold=alert_threshold)
    except Exception:
        return None


def maybe_update_correlations(monitor: Optional[CorrelationMonitor], 
                               novelty: Optional[float] = None,
                               curiosity: Optional[float] = None,
                               surprise: Optional[float] = None,
                               valence: Optional[float] = None,
                               struct_logger=None) -> None:
    """Update correlation monitor and emit alerts if any.
    
    Args:
        monitor: CorrelationMonitor instance or None
        novelty: Current novelty value
        curiosity: Current curiosity value
        surprise: Current surprise value
        valence: Current valence value
        struct_logger: Structured logger for emitting alerts
    """
    if monitor is None:
        return
    
    try:
        result = monitor.update(
            novelty=novelty,
            curiosity=curiosity,
            surprise=surprise,
            valence=valence
        )
        
        # Emit alerts if any
        if result['alerts'] and struct_logger:
            for alert in result['alerts']:
                try:
                    struct_logger.log_metric_row({
                        'event': 'metrics.correlation.delta_alert',
                        'pair': alert['pair'],
                        'old_corr': round(alert['old_corr'], 4),
                        'new_corr': round(alert['new_corr'], 4),
                        'delta': round(alert['delta'], 4)
                    })
                except Exception:
                    pass
    except Exception:
        pass
