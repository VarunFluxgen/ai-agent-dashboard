"""
AquaGen Helper Functions
Smart utility functions for common data operations.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


# ============================================================================
# PERFORMANCE OPTIMIZATION HELPERS
# ============================================================================

def suggest_api_params(query_type: str, num_days: int = 1, has_device_name: bool = False) -> Dict[str, Any]:
    """
    Suggest optimal API parameters for performance.

    Args:
        query_type: Type of query ('status', 'consumption', 'trend', 'comparison')
        num_days: Number of days needed (1, 7, 30, etc.)
        has_device_name: Whether query is for specific device

    Returns:
        Dict with suggested parameters and performance tips

    Example:
        suggestions = suggest_api_params('consumption', num_days=7, has_device_name=True)
        # Returns: {'use_unitId': True, 'type': 'CUSTOM', 'estimated_time': '2-3s'}
    """
    suggestions = {
        'use_unitId': has_device_name,
        'type': 'DAY',
        'estimated_time': '3-5s',
        'tips': []
    }

    # Optimize type parameter based on date range
    if num_days == 1:
        suggestions['type'] = 'DAY'
        suggestions['tips'].append("Use type='DAY' for single day with hourly breakdown")
    elif 2 <= num_days <= 31:
        suggestions['type'] = 'CUSTOM'
        suggestions['tips'].append(f"Use type='CUSTOM' for {num_days}-day range (1 API call)")
    elif num_days > 31 and num_days <= 365:
        suggestions['type'] = 'YEAR'
        suggestions['tips'].append("Use type='YEAR' for monthly breakdown")

    # Optimize unitId usage
    if has_device_name:
        suggestions['estimated_time'] = '1-2s'
        suggestions['tips'].append("Use unitId parameter - fetches only 1 device (10x faster!)")
    else:
        suggestions['tips'].append("Fetching all devices - consider if user really needs all")

    # Warn about inefficient patterns
    if num_days > 7 and not suggestions['use_unitId']:
        suggestions['warning'] = f"Fetching {num_days} days for all devices may be slow (>10s)"
        suggestions['tips'].append("Consider using date aggregation or filtering by device")

    return suggestions


def estimate_response_time(use_unitId: bool, num_days: int, category_count: int = 1) -> str:
    """
    Estimate API response time based on parameters.

    Args:
        use_unitId: Whether using unitId parameter
        num_days: Number of days in query
        category_count: Number of categories to query

    Returns:
        Estimated time range as string

    Example:
        time = estimate_response_time(use_unitId=True, num_days=1)
        # Returns: "1-2 seconds"
    """
    base_time = 1.5 if use_unitId else 4.0
    time_per_day = 0.1 if use_unitId else 0.3
    time_per_category = 2.0

    total_time = base_time + (num_days * time_per_day) + ((category_count - 1) * time_per_category)

    if total_time < 2:
        return "1-2 seconds"
    elif total_time < 5:
        return "2-5 seconds"
    elif total_time < 10:
        return "5-10 seconds"
    elif total_time < 20:
        return "10-20 seconds"
    else:
        return "20+ seconds (consider optimization)"


# ============================================================================
# DATA EXTRACTION HELPERS
# ============================================================================


# ============================================================================
# DATA EXTRACTION HELPERS
# ============================================================================

def extract_units(response: Dict[str, Any], deduplicate: bool = True, exclude_virtual: bool = False) -> List[Dict[str, Any]]:
    """
    Extract all units from API response (handles multiple response structures).

    Args:
        response: API response dict
        deduplicate: Remove duplicate units based on unitId (default: True)
        exclude_virtual: Exclude virtual/calculated units (standardCategoryId == 'VIRTUAL_CATEGORY')
                        Set to True for device counts to exclude non-physical devices.

    Returns:
        List of unit dicts with all their properties
    """
    units = []

    # Handle subCategories structure (deviceData, deviceDataV2)
    if 'subCategories' in response:
        for subcategory in response['subCategories']:
            for unit in subcategory.get('units', []):
                # Add subcategory context to unit
                unit['_subcategory'] = subcategory.get('displayName')
                unit['_subcategoryId'] = subcategory.get('id')
                units.append(unit)

    # Handle direct units dict structure (legacy)
    elif 'units' in response:
        units_dict = response['units']
        if isinstance(units_dict, dict):
            units = list(units_dict.values())
        else:
            units = units_dict

    # Handle data.units structure
    elif 'data' in response and 'units' in response['data']:
        units_data = response['data']['units']
        if isinstance(units_data, dict):
            units = list(units_data.values())
        else:
            units = units_data

    # Deduplicate by unitId (some units appear in multiple subcategories)
    if deduplicate and units:
        seen_ids = set()
        deduped_units = []
        for unit in units:
            unit_id = unit.get('unitId')
            if unit_id and unit_id not in seen_ids:
                seen_ids.add(unit_id)
                deduped_units.append(unit)
            elif not unit_id:
                # Keep units without IDs (shouldn't happen, but handle gracefully)
                deduped_units.append(unit)
        units = deduped_units

    # Filter out virtual units if requested
    # Virtual units (standardCategoryId == 'VIRTUAL_CATEGORY') are calculated/derived values,
    # NOT physical devices. They should be excluded from device counts and offline analysis.
    if exclude_virtual and units:
        units = [u for u in units if u.get('standardCategoryId') != 'VIRTUAL_CATEGORY']

    return units


def parse_date(date_input: Any, format: str = 'DD/MM/YYYY') -> str:
    """
    Parse basic date keywords into DD/MM/YYYY format.

    Supported inputs:
        - 'today', 'yesterday'
        - 'last week', 'last month'
        - DD/MM/YYYY or YYYY-MM-DD strings
        - datetime objects

    For month names, relative dates, or custom calculations, use datetime module directly:
        datetime(2025, 11, 1).strftime('%d/%m/%Y')  # November
        (datetime.now() - timedelta(days=3)).strftime('%d/%m/%Y')  # 3 days ago

    Args:
        date_input: Date string, datetime object, or keyword
        format: Output format (default: DD/MM/YYYY)

    Returns:
        Formatted date string

    Raises:
        ValueError: If input cannot be parsed
    """
    if isinstance(date_input, datetime):
        return date_input.strftime('%d/%m/%Y')

    if isinstance(date_input, str):
        date_lower = date_input.lower().strip()

        # Handle keywords
        if date_lower == 'today':
            return datetime.now().strftime('%d/%m/%Y')
        elif date_lower == 'yesterday':
            return (datetime.now() - timedelta(days=1)).strftime('%d/%m/%Y')
        elif date_lower == 'last week':
            return (datetime.now() - timedelta(days=7)).strftime('%d/%m/%Y')
        elif date_lower == 'last month':
            return (datetime.now() - timedelta(days=30)).strftime('%d/%m/%Y')

        # Try parsing date strings
        for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y']:
            try:
                dt = datetime.strptime(date_input.strip(), fmt)
                return dt.strftime('%d/%m/%Y')
            except ValueError:
                continue

        # Could not parse - raise error with guidance
        raise ValueError(
            f"Cannot parse '{date_input}'. "
            f"Use datetime module: datetime(2025, 11, 1).strftime('%d/%m/%Y')"
        )

    return datetime.now().strftime('%d/%m/%Y')


def get_last_n_months(n: int) -> tuple:
    """
    Get start and end dates for the last N complete months (excludes current month).

    Args:
        n: Number of complete months to go back

    Returns:
        (start_date, end_date) - tuple of datetime objects

    Examples:
        If today is Jan 22, 2026:
        - get_last_n_months(1) returns (Dec 1 2025, Dec 31 2025)
        - get_last_n_months(3) returns (Oct 1 2025, Dec 31 2025)
        - get_last_n_months(12) returns (Jan 1 2025, Dec 31 2025)
    """
    from dateutil.relativedelta import relativedelta

    # Get first day of current month
    first_of_current = datetime.now().replace(day=1)

    # End date: Last day of previous month
    end_date = first_of_current - timedelta(days=1)

    # Start date: First day of the month N months ago
    start_date = (first_of_current - relativedelta(months=n)).replace(day=1)

    return start_date, end_date


def validate_date_range(date_str: str, session: dict = None) -> tuple:
    """
    Validate date is within [Industry Start Date, Today].

    Args:
        date_str: Date string in DD/MM/YYYY format
        session: Optional session dict (uses client.session if not provided)

    Returns:
        (is_valid, message) - message is the date if valid, error if not
    """
    # Parse the date to validate
    try:
        requested = datetime.strptime(date_str, '%d/%m/%Y')
    except ValueError:
        return False, f"Invalid date format: '{date_str}'. Use DD/MM/YYYY."

    today = datetime.now()

    # Check future date
    if requested > today:
        return False, f"Cannot fetch data for future date ({date_str}). Data only available up to today ({today.strftime('%d/%m/%Y')})."

    # Get industry start date from session
    start_date_str = None
    if session:
        start_date_str = session.get('context', {}).get(
            'industry', {}).get('startDate')
    else:
        # Try to get from client if session not provided
        try:
            from api_client import get_api_client
            client = get_api_client()
            start_date_str = client.session.get(
                'context', {}).get('industry', {}).get('startDate')
        except:
            pass

    if start_date_str:
        # Try multiple date formats for robustness
        for fmt in ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y']:
            try:
                start_date = datetime.strptime(start_date_str, fmt)
                if requested < start_date:
                    return False, f"Date {date_str} is before industry start ({start_date_str}). Data only available from {start_date_str} onwards."
                break
            except ValueError:
                continue

    return True, date_str


def filter_units(units: List[Dict[str, Any]], **criteria) -> List[Dict[str, Any]]:
    """
    Filter units by various criteria.

    Args:
        units: List of unit dicts
        **criteria: Filter criteria (e.g., online=True, consumption=False)

    Returns:
        Filtered list of units
    """
    filtered = units

    for key, value in criteria.items():
        if key == 'online':
            filtered = [u for u in filtered if u.get('online') == value]
        elif key == 'consumption':
            filtered = [u for u in filtered if u.get('consumption') == value]
        elif key == 'unitId':
            filtered = [u for u in filtered if u.get('unitId') == value]
        elif key == 'category':
            filtered = [u for u in filtered if u.get(
                'standardCategoryId') == value]
        elif key == 'subcategory':
            filtered = [u for u in filtered if u.get('_subcategory') == value]
        else:
            # Generic filter
            filtered = [u for u in filtered if u.get(key) == value]

    return filtered


def calculate_offline_units(units: List[Dict[str, Any]], exclude_virtual: bool = True) -> Dict[str, Any]:
    """
    Calculate offline unit statistics.

    IMPORTANT: By default, excludes virtual units from counts.
    Virtual units (standardCategoryId == 'VIRTUAL_CATEGORY') are calculated/derived values,
    NOT physical devices. They should NOT be counted as offline devices.

    Args:
        units: List of unit dicts
        exclude_virtual: Exclude virtual/calculated units from counts (default: True)

    Returns:
        Dict with offline stats
    """
    # Filter out virtual units by default
    # Virtual units are calculated values, not physical devices
    if exclude_virtual:
        units = [u for u in units if u.get('standardCategoryId') != 'VIRTUAL_CATEGORY']

    offline_units = [u for u in units if not u.get('online', True)]
    online_units = [u for u in units if u.get('online', True)]

    return {
        'total_units': len(units),
        'online_count': len(online_units),
        'offline_count': len(offline_units),
        'offline_percentage': (len(offline_units) / len(units) * 100) if units else 0,
        'offline_units': offline_units
    }


def aggregate_by_subcategory(units: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Aggregate units by subcategory.

    Args:
        units: List of unit dicts

    Returns:
        Dict mapping subcategory to aggregated data
    """
    aggregated = {}

    for unit in units:
        subcat = unit.get('_subcategory', 'Unknown')
        if subcat not in aggregated:
            aggregated[subcat] = {
                'units': [],
                'total_value': 0,
                'online_count': 0,
                'offline_count': 0
            }

        aggregated[subcat]['units'].append(unit)
        aggregated[subcat]['total_value'] += unit.get('value1', 0) or 0
        if unit.get('online'):
            aggregated[subcat]['online_count'] += 1
        else:
            aggregated[subcat]['offline_count'] += 1

    return aggregated


def extract_graph_data(unit: Dict[str, Any], graph_key: str = 'graph1') -> List[Dict[str, Any]]:
    """
    Extract and clean graph data from unit.

    Args:
        unit: Unit dict
        graph_key: Key for graph data (default: 'graph1')

    Returns:
        List of data points with cleaned values
    """
    graph = unit.get(graph_key, [])
    if not graph:
        return []

    # Filter out null/None values
    cleaned = []
    for point in graph:
        if point.get('y') is not None:
            cleaned.append({
                'x': point.get('x'),
                'y': point.get('y'),
                'date': point.get('x4'),
                'timestamp': point.get('x1')
            })

    return cleaned


def calculate_trend(graph_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate trend from graph data.

    Args:
        graph_data: List of data points with 'y' values

    Returns:
        Dict with trend analysis
    """
    if not graph_data or len(graph_data) < 2:
        return {'trend': 'insufficient_data'}

    values = [p['y'] for p in graph_data if p.get('y') is not None]
    if not values:
        return {'trend': 'no_data'}

    # Simple trend analysis
    first_half = values[:len(values)//2]
    second_half = values[len(values)//2:]

    avg_first = sum(first_half) / len(first_half)
    avg_second = sum(second_half) / len(second_half)

    change_pct = ((avg_second - avg_first) /
                  avg_first * 100) if avg_first > 0 else 0

    return {
        'trend': 'increasing' if change_pct > 5 else 'decreasing' if change_pct < -5 else 'stable',
        'change_percentage': round(change_pct, 2),
        'average_first_half': round(avg_first, 2),
        'average_second_half': round(avg_second, 2),
        'min': min(values),
        'max': max(values),
        'avg': round(sum(values) / len(values), 2)
    }


def find_anomalies(units: List[Dict[str, Any]], threshold_multiplier: float = 2.0) -> List[Dict[str, Any]]:
    """
    Find units with anomalous consumption (statistical outliers).

    Args:
        units: List of unit dicts
        threshold_multiplier: How many std deviations for outlier (default: 2.0)

    Returns:
        List of anomalous units with analysis
    """
    values = [u.get('value1', 0) for u in units if u.get(
        'value1') is not None and u.get('value1') > 0]
    if len(values) < 3:
        return []

    # Calculate stats
    mean = sum(values) / len(values)
    variance = sum((x - mean) ** 2 for x in values) / len(values)
    std_dev = variance ** 0.5

    threshold_upper = mean + (std_dev * threshold_multiplier)
    threshold_lower = mean - (std_dev * threshold_multiplier)

    # Find anomalies
    anomalies = []
    for unit in units:
        value = unit.get('value1', 0)
        if value and (value > threshold_upper or value < threshold_lower):
            z_score = (value - mean) / std_dev if std_dev > 0 else 0
            anomalies.append({
                'unit': unit,
                'value': value,
                'z_score': round(z_score, 2),
                'deviation_from_mean': round(value - mean, 2),
                'type': 'high' if value > threshold_upper else 'low'
            })

    return sorted(anomalies, key=lambda x: abs(x['z_score']), reverse=True)


def compare_periods(data1: List[Dict[str, Any]], data2: List[Dict[str, Any]],
                    key: str = 'value1') -> Dict[str, Any]:
    """
    Compare data between two time periods.

    Args:
        data1: First period data (list of units or data points)
        data2: Second period data
        key: Key to compare (default: 'value1')

    Returns:
        Comparison analysis
    """
    total1 = sum(d.get(key, 0) or 0 for d in data1)
    total2 = sum(d.get(key, 0) or 0 for d in data2)

    change = total2 - total1
    change_pct = (change / total1 * 100) if total1 > 0 else 0

    return {
        'period1_total': round(total1, 2),
        'period2_total': round(total2, 2),
        'absolute_change': round(change, 2),
        'percentage_change': round(change_pct, 2),
        'direction': 'increase' if change > 0 else 'decrease' if change < 0 else 'no_change',
        'period1_count': len(data1),
        'period2_count': len(data2)
    }


def format_summary(data: Dict[str, Any]) -> str:
    """
    Format data into human-readable summary.

    Args:
        data: Data dict to summarize

    Returns:
        Formatted string
    """
    lines = []

    if 'total_units' in data:
        lines.append(f"Total Units: {data['total_units']}")
        lines.append(
            f"Online: {data['online_count']} ({data['online_count']/data['total_units']*100:.1f}%)")
        lines.append(
            f"Offline: {data['offline_count']} ({data['offline_percentage']:.1f}%)")

    if 'trend' in data:
        lines.append(f"\nTrend: {data['trend'].upper()}")
        if 'change_percentage' in data:
            lines.append(f"Change: {data['change_percentage']:+.1f}%")

    if 'period1_total' in data:
        lines.append(f"\nPeriod 1: {data['period1_total']}")
        lines.append(f"Period 2: {data['period2_total']}")
        lines.append(
            f"Change: {data['percentage_change']:+.1f}% ({data['direction']})")

    return '\n'.join(lines)


def smart_pagination(total_items: int, items_per_page: int = 50) -> List[Dict[str, int]]:
    """
    Calculate smart pagination parameters.

    Args:
        total_items: Total number of items
        items_per_page: Items per page (default: 50)

    Returns:
        List of dicts with skip/limit values for each page
    """
    pages = []
    skip = 0

    while skip < total_items:
        pages.append({
            'skip': skip,
            'limit': items_per_page,
            'page': len(pages) + 1
        })
        skip += items_per_page

    return pages


# ============================================================================
# USER-FRIENDLY OUTPUT HELPERS
# ============================================================================

def format_unit_list(units: List[Dict[str, Any]],
                     include_status: bool = True,
                     include_value: bool = False,
                     max_units: int = None) -> str:
    """
    Format units for user-friendly display (hides technical IDs).

    Args:
        units: List of unit dicts
        include_status: Show online/offline status
        include_value: Show values
        max_units: Maximum units to display (None = all)

    Returns:
        Formatted string ready for user display (no unitIds!)
    """
    if not units:
        return "No units found"

    display_units = units[:max_units] if max_units else units
    lines = []

    for unit in display_units:
        name = unit.get('displayName', unit.get('unitName', 'Unknown'))
        parts = [f"• {name}"]

        if include_status:
            if not unit.get('online', True):
                parts.append("(Offline)")

        if include_value and unit.get('value1') is not None:
            value = unit.get('value1', 0)
            parts.append(f"- {value:.2f} kL")

        lines.append(" ".join(parts))

    result = "\n".join(lines)

    # Add "and X more..." if truncated
    if max_units and len(units) > max_units:
        result += f"\n... and {len(units) - max_units} more"

    return result


def format_value(value: Any, unit: str = "", decimals: int = 2) -> str:
    """
    Format numeric value for user display.

    Args:
        value: Numeric value
        unit: Unit label (kL, kWh, etc.)
        decimals: Decimal places

    Returns:
        Formatted string
    """
    if value is None:
        return "--"

    try:
        num_value = float(value)
        formatted = f"{num_value:,.{decimals}f}"
        if unit:
            formatted += f" {unit}"
        return formatted
    except (ValueError, TypeError):
        return str(value)


def summarize_statistics(units: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate user-friendly statistics from units data.

    Args:
        units: List of unit dicts

    Returns:
        Dict with formatted statistics
    """
    if not units:
        return {
            'total': 0,
            'online': 0,
            'offline': 0,
            'summary': "No data available"
        }

    online_units = [u for u in units if u.get('online', True)]
    offline_units = [u for u in units if not u.get('online', True)]

    return {
        'total': len(units),
        'online': len(online_units),
        'offline': len(offline_units),
        'online_pct': (len(online_units) / len(units) * 100) if units else 0,
        'summary': f"{len(offline_units)} out of {len(units)} devices offline"
        if offline_units
        else f"All {len(units)} devices online"
    }


# ============================================================================
# ALERT ANALYSIS HELPERS
# ============================================================================

def discover_alert_types(response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Discover what alert types exist in the API response for this user.

    Different users/industries have different alert configurations enabled.
    Use this to dynamically identify what alert types are available.

    Args:
        response: Full alerts API response from /api/user/alerts

    Returns:
        Dict with discovered types, counts, and categorizations

    Example:
        response = client.get('/api/user/alerts', params={'date': parse_date('today')})
        types = discover_alert_types(response)
        print(f"This user has: {types['all_types']}")
    """
    from collections import Counter

    general = response.get('generalAlerts', {}).get('alerts', {})
    offline = response.get('offlineAlerts', {}).get('alerts', {})

    all_general = general.get('today', []) + general.get('currentMonth', [])
    all_offline = offline.get('today', []) + offline.get('currentMonth', [])

    # Count main types (Level 1)
    general_types = Counter(a.get('type', 'unknown') for a in all_general)

    # Count sub-types (Level 2) from meta.alertType
    sub_types = Counter(
        a.get('meta', {}).get('alertType', 'none')
        for a in all_general
        if a.get('meta', {}).get('alertType')
    )

    # Count offline event types (body field)
    offline_bodies = Counter(a.get('body', 'unknown') for a in all_offline)

    # Categorize types by keywords
    threshold_types = [t for t in general_types if any(
        kw in t.lower() for kw in ['threshold', 'limit', 'exceed']
    )]
    flow_types = [t for t in general_types if 'flow' in t.lower()]
    quality_types = [t for t in general_types if 'quality' in t.lower()]
    level_types = [t for t in general_types if 'level' in t.lower()]
    energy_types = [t for t in general_types if 'energy' in t.lower()]

    return {
        'all_types': dict(general_types),
        'sub_types': dict(sub_types),
        'offline_types': dict(offline_bodies),
        'threshold_types': threshold_types,
        'flow_types': flow_types,
        'quality_types': quality_types,
        'level_types': level_types,
        'energy_types': energy_types,
        'total_general': sum(general_types.values()),
        'total_offline': sum(offline_bodies.values())
    }


def count_unique_days(alerts: List[Dict[str, Any]]) -> int:
    """
    Count unique days from alert list (not event count).

    CRITICAL: When a device crosses 90%, 100%, 125% on the same day,
    that creates 3 alerts but should count as 1 day.

    Args:
        alerts: List of alert dicts with 'date' field (format: DD-MM-YYYY)

    Returns:
        Number of unique days

    Example:
        daily_alerts = [a for a in all_alerts if a.get('type') == 'unit_threshold']
        days = count_unique_days(daily_alerts)
        print(f"Crossed threshold on {days} different days")
    """
    return len(set(a.get('date') for a in alerts if a.get('date')))


def count_unique_devices(alerts: List[Dict[str, Any]], event_type: str = None) -> Dict[str, Any]:
    """
    Count unique devices from alert events.

    CRITICAL: Multiple alerts for the same device should count as 1 device.
    Use this for questions like "how many devices went offline" (not "how many offline events").

    Args:
        alerts: List of alert dicts
        event_type: Optional filter for 'body' field ('offline', 'online', or None for all)

    Returns:
        Dict with device count and device names (using title field for display)

    Example:
        offline_alerts = response.get('offlineAlerts', {}).get('alerts', {})
        all_offline = offline_alerts.get('today', []) + offline_alerts.get('currentMonth', [])
        result = count_unique_devices(all_offline, event_type='offline')
        print(f"{result['count']} unique devices went offline: {result['device_names']}")
    """
    if event_type:
        alerts = [a for a in alerts if a.get('body') == event_type]

    # Use unitId for uniqueness, title for display
    unique_ids = set(a.get('unitId') for a in alerts if a.get('unitId'))
    device_names = list(set(
        a.get('title', 'Unknown')
        for a in alerts
        if a.get('unitId') in unique_ids
    ))

    return {
        'count': len(unique_ids),
        'device_names': device_names
    }


def get_currently_offline_devices(alerts_response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get devices that are CURRENTLY offline from alerts API response.

    CRITICAL: This determines current offline status by finding the LATEST event per device.
    - If latest event is "offline" → device is currently offline
    - If latest event is "online" → device is currently online
    - Deduplicates by unitId (same device may have multiple events)

    Args:
        alerts_response: Full response from /api/user/alerts/dateRange with alert_type=offline

    Returns:
        Dict with currently offline device stats:
        {
            'offline_count': int,
            'offline_devices': [{'unitId': str, 'title': str, 'status': str, 'time': str}, ...],
            'total_events': int
        }

    Example:
        response = client.get('/api/user/alerts/dateRange', params={
            'startDate': '10/01/2026',
            'endDate': '10/01/2026',
            'alert_type': 'offline'
        })
        result = get_currently_offline_devices(response)
        print(f"{result['offline_count']} devices currently offline")
        for device in result['offline_devices']:
            print(f"  - {device['title']}: {device['status']}")
    """
    from datetime import datetime

    # Extract alerts from response
    offline_alerts_data = alerts_response.get('offlineAlerts', {}).get('alerts')

    # Handle new /dateRange endpoint format (direct array)
    if isinstance(offline_alerts_data, list):
        all_alerts = offline_alerts_data
    # Handle old /alerts endpoint format (dict with today/currentMonth)
    elif isinstance(offline_alerts_data, dict):
        all_alerts = offline_alerts_data.get('currentMonth', []) or []
        # Add today's alerts if present
        today_alerts = offline_alerts_data.get('today', []) or []
        all_alerts = today_alerts + all_alerts
    else:
        all_alerts = []

    # Group alerts by unitId and find latest event per device
    device_status = {}

    for alert in all_alerts:
        unit_id = alert.get('unitId')
        if not unit_id:
            continue

        # Parse datetime from date and time fields (format: "10-01-2026" and "05:34 PM")
        date_str = alert.get('date', '')
        time_str = alert.get('time', '')

        try:
            # Combine date and time for comparison
            datetime_str = f"{date_str} {time_str}"
            # Parse format: "10-01-2026 05:34 PM"
            event_time = datetime.strptime(datetime_str, '%d-%m-%Y %I:%M %p')
        except:
            # If parsing fails, use current time as fallback
            event_time = datetime.now()

        # Track latest event per device
        if unit_id not in device_status or event_time > device_status[unit_id]['event_time']:
            device_status[unit_id] = {
                'unitId': unit_id,
                'title': alert.get('title', 'Unknown'),
                'body': alert.get('body'),  # 'offline' or 'online'
                'status': alert.get('description', {}).get('status', 'Unknown status'),
                'time': datetime_str,
                'event_time': event_time,
                'category': alert.get('standardCategoryId', 'Unknown')
            }

    # Filter to only currently offline devices (latest event is 'offline')
    currently_offline = [
        {
            'unitId': data['unitId'],
            'title': data['title'],
            'status': data['status'],
            'time': data['time'],
            'category': data['category']
        }
        for data in device_status.values()
        if data['body'] == 'offline'
    ]

    return {
        'offline_count': len(currently_offline),
        'offline_devices': currently_offline,
        'total_events': len(all_alerts),
        'total_meta': alerts_response.get('offlineAlerts', {}).get('meta', {}).get('total', 0)
    }


def extract_alerts_by_type(response: Dict[str, Any], alert_type: str,
                           sub_type: str = None, bucket: str = 'general') -> List[Dict[str, Any]]:
    """
    Extract alerts filtered by type and optional sub-type.

    Args:
        response: Full alerts API response
        alert_type: Main type to filter by (e.g., 'unit_threshold', 'monthly_threshold')
        sub_type: Optional sub-type from meta.alertType (e.g., 'alert_90', 'alert_100')
        bucket: 'general' for generalAlerts, 'offline' for offlineAlerts

    Returns:
        List of matching alerts

    Example:
        # Get all daily threshold alerts
        daily = extract_alerts_by_type(response, 'unit_threshold')

        # Get only 100% (limit reached) alerts
        limit_reached = extract_alerts_by_type(response, 'unit_threshold', sub_type='alert_100')

        # Get monthly threshold alerts
        monthly = extract_alerts_by_type(response, 'monthly_threshold')
    """
    if bucket == 'offline':
        alerts_data = response.get('offlineAlerts', {}).get('alerts', {})
    else:
        alerts_data = response.get('generalAlerts', {}).get('alerts', {})

    all_alerts = alerts_data.get('today', []) + alerts_data.get('currentMonth', [])

    # Filter by main type
    filtered = [a for a in all_alerts if a.get('type') == alert_type]

    # Filter by sub-type if specified
    if sub_type:
        filtered = [a for a in filtered if a.get('meta', {}).get('alertType') == sub_type]

    return filtered


def group_alerts_by_device(alerts: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Group alerts by device name for per-device analysis.

    Args:
        alerts: List of alert dicts

    Returns:
        Dict mapping device name (title) to list of alerts

    Example:
        daily_alerts = extract_alerts_by_type(response, 'unit_threshold')
        by_device = group_alerts_by_device(daily_alerts)
        for device, device_alerts in by_device.items():
            unique_days = count_unique_days(device_alerts)
            print(f"{device}: crossed threshold on {unique_days} days")
    """
    from collections import defaultdict
    grouped = defaultdict(list)
    for alert in alerts:
        device_name = alert.get('title', 'Unknown')
        grouped[device_name].append(alert)
    return dict(grouped)


def get_alert_message(alert: Dict[str, Any]) -> str:
    """
    Get the human-readable status message from an alert.

    IMPORTANT: The API already formats messages in description.status.
    Always use this instead of trying to construct messages from type fields.

    Args:
        alert: Single alert dict

    Returns:
        Human-readable status message

    Example:
        for alert in alerts:
            print(f"[{alert.get('date')} {alert.get('time')}] {get_alert_message(alert)}")
    """
    return alert.get('description', {}).get('status', 'No status message available')


def get_todays_alerts(response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get ALL of today's alerts from BOTH buckets (generalAlerts + offlineAlerts).

    CRITICAL: The alerts API returns TWO separate buckets:
    - generalAlerts.alerts.today: Threshold violations, flow alerts, quality alerts
    - offlineAlerts.alerts.today: Device offline/online status events

    You MUST check BOTH buckets to get complete today's alerts!

    Args:
        response: Full alerts API response from /api/user/alerts

    Returns:
        Dict with today's alerts from both buckets:
        {
            'general': [...],           # Today's general alerts
            'offline': [...],           # Today's offline/online events
            'all': [...],               # Combined list of all alerts
            'general_count': int,
            'offline_count': int,
            'total_count': int
        }

    Example:
        response = client.get('/api/user/alerts', params={'date': parse_date('today')})
        todays = get_todays_alerts(response)
        print(f"Today's alerts: {todays['total_count']}")
        print(f"  - General: {todays['general_count']}")
        print(f"  - Offline events: {todays['offline_count']}")
    """
    # Get today's alerts from BOTH buckets
    general_today = response.get('generalAlerts', {}).get('alerts', {}).get('today', [])
    offline_today = response.get('offlineAlerts', {}).get('alerts', {}).get('today', [])

    return {
        'general': general_today,
        'offline': offline_today,
        'all': general_today + offline_today,
        'general_count': len(general_today),
        'offline_count': len(offline_today),
        'total_count': len(general_today) + len(offline_today)
    }


def filter_alerts_by_date_range(alerts: List[Dict[str, Any]], start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """
    Filter alerts by specific date range.

    CRITICAL: The alerts API returns ALL alerts for the entire month,
    but user queries like "last 7 days" or "Feb 25 - March 10" need FILTERED results!

    Args:
        alerts: List of alert dicts
        start_date: Start date in DD/MM/YYYY or DD-MM-YYYY format
        end_date: End date in DD/MM/YYYY or DD-MM-YYYY format

    Returns:
        Filtered list of alerts within the date range (inclusive)

    Example:
        # User asks: "alerts from last 7 days" (March 10-17)
        # API returns: ALL March alerts (March 1-17)
        # Filter to: Only March 10-17
        filtered = filter_alerts_by_date_range(all_alerts, '10/03/2026', '17/03/2026')
    """
    from datetime import datetime

    # Parse start and end dates
    try:
        # Try DD/MM/YYYY format first
        start_dt = datetime.strptime(start_date, '%d/%m/%Y')
        end_dt = datetime.strptime(end_date, '%d/%m/%Y')
    except ValueError:
        # Try DD-MM-YYYY format (API response format)
        try:
            start_dt = datetime.strptime(start_date, '%d-%m-%Y')
            end_dt = datetime.strptime(end_date, '%d-%m-%Y')
        except ValueError:
            # If parsing fails, return all alerts (no filtering)
            return alerts

    filtered = []
    for alert in alerts:
        alert_date_str = alert.get('date')
        if not alert_date_str:
            continue

        # Parse alert date (format: DD-MM-YYYY from API)
        try:
            alert_dt = datetime.strptime(alert_date_str, '%d-%m-%Y')
        except ValueError:
            # Try alternate format
            try:
                alert_dt = datetime.strptime(alert_date_str, '%d/%m/%Y')
            except ValueError:
                continue

        # Check if alert is within range (inclusive)
        if start_dt <= alert_dt <= end_dt:
            filtered.append(alert)

    return filtered


def get_alerts_from_date_range(response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get alerts from /api/user/alerts/dateRange endpoint response.

    NEW ENDPOINT FORMAT: /api/user/alerts/dateRange
    - Takes explicit startDate and endDate parameters
    - Returns alerts directly as arrays (no today/currentMonth buckets)
    - Server-side filtering (no manual date filtering needed!)

    Args:
        response: Response from /api/user/alerts/dateRange endpoint

    Returns:
        Dict with alerts from the date range:
        {
            'general': [...],           # General alerts
            'offline': [...],           # Offline/online events
            'all': [...],               # Combined list
            'general_count': int,
            'offline_count': int,
            'total_count': int
        }

    Example:
        response = client.get('/api/user/alerts/dateRange', params={
            'startDate': '10/03/2026',
            'endDate': '14/03/2026',
            'alert_type': 'offline'  # Optional filter
        })
        alerts = get_alerts_from_date_range(response)
        print(f"Total alerts in range: {alerts['total_count']}")
    """
    general_alerts = response.get('generalAlerts', {}).get('alerts') or []
    offline_alerts = response.get('offlineAlerts', {}).get('alerts') or []

    # Ensure they are lists (new endpoint returns direct arrays)
    if not isinstance(general_alerts, list):
        general_alerts = []
    if not isinstance(offline_alerts, list):
        offline_alerts = []

    return {
        'general': general_alerts,
        'offline': offline_alerts,
        'all': general_alerts + offline_alerts,
        'general_count': len(general_alerts),
        'offline_count': len(offline_alerts),
        'total_count': len(general_alerts) + len(offline_alerts)
    }


def get_all_alerts(response: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get ALL alerts from BOTH time buckets (today + currentMonth) and BOTH alert types.

    Use this for "this month", "show all alerts", or any query that needs complete data.
    Deduplicates by alert ID to avoid double-counting.

    Args:
        response: Full alerts API response from /api/user/alerts

    Returns:
        Dict with combined alerts from both buckets:
        {
            'general': [...],           # All general alerts (deduplicated)
            'offline': [...],           # All offline/online events (deduplicated)
            'all': [...],               # Combined list
            'general_count': int,
            'offline_count': int,
            'total_count': int
        }

    Example:
        response = client.get('/api/user/alerts', params={'date': parse_date('today')})
        all_alerts = get_all_alerts(response)
        print(f"Total alerts this month (including today): {all_alerts['total_count']}")
    """
    seen_ids = set()
    general_all = []
    offline_all = []

    for bucket in ['today', 'currentMonth']:
        for alert in response.get('generalAlerts', {}).get('alerts', {}).get(bucket, []):
            if alert.get('id') not in seen_ids:
                seen_ids.add(alert.get('id'))
                general_all.append(alert)
        for alert in response.get('offlineAlerts', {}).get('alerts', {}).get(bucket, []):
            if alert.get('id') not in seen_ids:
                seen_ids.add(alert.get('id'))
                offline_all.append(alert)

    return {
        'general': general_all,
        'offline': offline_all,
        'all': general_all + offline_all,
        'general_count': len(general_all),
        'offline_count': len(offline_all),
        'total_count': len(general_all) + len(offline_all)
    }
