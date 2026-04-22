"""
Common Data Analysis Functions.
Provides analytics utilities for all agents.
"""
import logging
from typing import List, Dict, Any, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)


def detect_anomalies(data: List[Dict[str, Any]], threshold_std: float = 2.0) -> List[Dict[str, Any]]:
    """
    Detect anomalies using statistical outlier detection.

    Args:
        data: List of data points with 'value' field
        threshold_std: Number of standard deviations for outlier

    Returns:
        List of anomaly dictionaries
    """
    if not data or len(data) < 3:
        return []

    values = [d.get('value', 0) for d in data if d.get('value') is not None]
    if not values:
        return []

    # Calculate mean and std dev
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    std_dev = variance ** 0.5

    threshold_upper = mean + (std_dev * threshold_std)
    threshold_lower = mean - (std_dev * threshold_std)

    # Find anomalies
    anomalies = []
    for i, point in enumerate(data):
        value = point.get('value')
        if value is not None and (value > threshold_upper or value < threshold_lower):
            z_score = (value - mean) / std_dev if std_dev > 0 else 0
            anomalies.append({
                'index': i,
                'value': value,
                'z_score': round(z_score, 2),
                'deviation': round(value - mean, 2),
                'type': 'high' if value > threshold_upper else 'low',
                'timestamp': point.get('timestamp'),
                'unit_name': point.get('unit_name')
            })

    return sorted(anomalies, key=lambda x: abs(x['z_score']), reverse=True)


def calculate_trend(data: List[Dict[str, Any]], window_size: int = None) -> Dict[str, Any]:
    """
    Calculate trend direction and magnitude.

    Args:
        data: List of data points with 'value' field
        window_size: Optional window size for moving average

    Returns:
        Trend analysis dictionary
    """
    if not data or len(data) < 2:
        return {'trend': 'insufficient_data'}

    values = [d.get('value', 0) for d in data if d.get('value') is not None]
    if not values:
        return {'trend': 'no_data'}

    # Compare first half to second half
    mid = len(values) // 2
    first_half_avg = sum(values[:mid]) / len(values[:mid])
    second_half_avg = sum(values[mid:]) / len(values[mid:])

    change = second_half_avg - first_half_avg
    change_pct = (change / first_half_avg * 100) if first_half_avg > 0 else 0

    return {
        'trend': 'increasing' if change_pct > 5 else 'decreasing' if change_pct < -5 else 'stable',
        'change_percentage': round(change_pct, 2),
        'first_half_average': round(first_half_avg, 2),
        'second_half_average': round(second_half_avg, 2),
        'absolute_change': round(change, 2),
        'min': min(values),
        'max': max(values),
        'avg': round(sum(values) / len(values), 2)
    }


def calculate_statistics(values: List[float]) -> Dict[str, float]:
    """
    Calculate basic statistics.

    Args:
        values: List of numeric values

    Returns:
        Statistics dictionary
    """
    if not values:
        return {
            'count': 0,
            'min': 0,
            'max': 0,
            'mean': 0,
            'median': 0,
            'std_dev': 0
        }

    sorted_values = sorted(values)
    count = len(values)
    mean = sum(values) / count
    median = sorted_values[count // 2] if count % 2 == 1 else (sorted_values[count // 2 - 1] + sorted_values[count // 2]) / 2

    variance = sum((x - mean) ** 2 for x in values) / count
    std_dev = variance ** 0.5

    return {
        'count': count,
        'min': round(min(values), 2),
        'max': round(max(values), 2),
        'mean': round(mean, 2),
        'median': round(median, 2),
        'std_dev': round(std_dev, 2),
        'total': round(sum(values), 2)
    }


def compare_periods(period1_data: List[Dict[str, Any]],
                    period2_data: List[Dict[str, Any]],
                    value_key: str = 'value') -> Dict[str, Any]:
    """
    Compare two time periods.

    Args:
        period1_data: First period data
        period2_data: Second period data
        value_key: Key to extract values

    Returns:
        Comparison dictionary
    """
    values1 = [d.get(value_key, 0) for d in period1_data if d.get(value_key) is not None]
    values2 = [d.get(value_key, 0) for d in period2_data if d.get(value_key) is not None]

    total1 = sum(values1) if values1 else 0
    total2 = sum(values2) if values2 else 0

    change = total2 - total1
    change_pct = (change / total1 * 100) if total1 > 0 else 0

    return {
        'period1_total': round(total1, 2),
        'period2_total': round(total2, 2),
        'absolute_change': round(change, 2),
        'percentage_change': round(change_pct, 2),
        'direction': 'increase' if change > 0 else 'decrease' if change < 0 else 'no_change',
        'period1_count': len(values1),
        'period2_count': len(values2),
        'period1_avg': round(total1 / len(values1), 2) if values1 else 0,
        'period2_avg': round(total2 / len(values2), 2) if values2 else 0
    }


def filter_by_threshold(data: List[Dict[str, Any]], threshold: float,
                        value_key: str = 'value', comparison: str = 'above') -> List[Dict[str, Any]]:
    """
    Filter data by threshold.

    Args:
        data: List of data points
        threshold: Threshold value
        value_key: Key to check
        comparison: 'above' or 'below'

    Returns:
        Filtered data list
    """
    if comparison == 'above':
        return [d for d in data if d.get(value_key, 0) > threshold]
    elif comparison == 'below':
        return [d for d in data if d.get(value_key, 0) < threshold]
    else:
        return data


def aggregate_by_field(data: List[Dict[str, Any]], group_by: str,
                       aggregate_field: str = 'value') -> Dict[str, Dict[str, Any]]:
    """
    Aggregate data by a field.

    Args:
        data: List of data points
        group_by: Field to group by
        aggregate_field: Field to aggregate

    Returns:
        Dictionary mapping group_by values to aggregated data
    """
    groups = {}

    for item in data:
        group_key = item.get(group_by, 'Unknown')
        if group_key not in groups:
            groups[group_key] = {
                'items': [],
                'total': 0,
                'count': 0,
                'min': float('inf'),
                'max': float('-inf')
            }

        value = item.get(aggregate_field, 0)
        if value is not None:
            groups[group_key]['items'].append(item)
            groups[group_key]['total'] += value
            groups[group_key]['count'] += 1
            groups[group_key]['min'] = min(groups[group_key]['min'], value)
            groups[group_key]['max'] = max(groups[group_key]['max'], value)

    # Calculate averages
    for group_key in groups:
        count = groups[group_key]['count']
        if count > 0:
            groups[group_key]['average'] = round(groups[group_key]['total'] / count, 2)
        else:
            groups[group_key]['average'] = 0
            groups[group_key]['min'] = 0
            groups[group_key]['max'] = 0

    return groups


def extract_time_series(data: List[Dict[str, Any]], time_key: str = 'timestamp',
                        value_key: str = 'value') -> Tuple[List[str], List[float]]:
    """
    Extract time series data for plotting.

    Args:
        data: List of data points
        time_key: Key for timestamp
        value_key: Key for value

    Returns:
        Tuple of (timestamps, values)
    """
    timestamps = []
    values = []

    for item in data:
        if time_key in item and value_key in item:
            timestamps.append(item[time_key])
            values.append(item[value_key])

    return timestamps, values


def calculate_moving_average(values: List[float], window: int = 3) -> List[float]:
    """
    Calculate moving average.

    Args:
        values: List of values
        window: Window size

    Returns:
        List of moving averages
    """
    if len(values) < window:
        return values

    moving_avg = []
    for i in range(len(values)):
        if i < window - 1:
            moving_avg.append(sum(values[:i+1]) / (i+1))
        else:
            moving_avg.append(sum(values[i-window+1:i+1]) / window)

    return moving_avg
