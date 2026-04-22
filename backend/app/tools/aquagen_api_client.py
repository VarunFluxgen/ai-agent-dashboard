"""
Complete Aquagen API Client.
Handles all REST API endpoints for IoT data retrieval.
"""
import logging
import os
import requests
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

API_BASE_URL = "https://prod-aquagen.azurewebsites.net"


class AquagenAPIClient:
    """
    Complete API client for Aquagen REST API.
    Supports all major endpoints with authentication and error handling.
    """

    def __init__(self, access_token: str = None, refresh_token: str = None):
        """
        Initialize API client.

        Args:
            access_token: Optional bearer token
            refresh_token: Optional refresh token
        """
        self.base_url = API_BASE_URL
        self.access_token = access_token
        self.refresh_token = refresh_token

    def _get_headers(self, include_auth: bool = True) -> Dict[str, str]:
        """
        Build request headers.

        Args:
            include_auth: Whether to include authorization

        Returns:
            Headers dictionary
        """
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        if include_auth and self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        return headers

    def login(self, username: str, password: str, login_type: str = "DEFAULT") -> Dict[str, Any]:
        """
        Authenticate user.

        Args:
            username: User email or username
            password: User password
            login_type: Login type

        Returns:
            Login response with tokens

        Raises:
            requests.RequestException: On API error
        """
        try:
            response = requests.get(
                f"{self.base_url}/api/user/user/login",
                headers={
                    "accept": "application/json",
                    "username": username,
                    "password": password,
                    "LoginType": login_type
                },
                params={"format": "v1"},
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            if data.get('status') == 'success':
                self.access_token = data.get('token', '').replace('Bearer ', '')
                self.refresh_token = data.get('refreshToken', '').replace('Bearer ', '')
                return data
            else:
                raise ValueError("Login failed")

        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise

    def get_dashboard_summary(self, jwt: str = None) -> Dict[str, Any]:
        """
        Get dashboard landing page summary.

        Args:
            jwt: Optional JWT token

        Returns:
            Dashboard data with device counts, consumption, alerts
        """
        params = {}
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/landingPage",
                params=params,
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Dashboard summary failed: {e}")
            raise

    def get_device_data(self, date: str, category: str = None, unit_id: str = None,
                        type: str = "DAY", jwt: str = None) -> Dict[str, Any]:
        """
        Get device data (legacy endpoint).

        Args:
            date: Date in DD/MM/YYYY format
            category: Optional category filter
            unit_id: Optional specific unit ID
            type: DAY, WEEK, MONTH, YEAR, CUSTOM
            jwt: Optional JWT token

        Returns:
            Device data response
        """
        params = {"date": date, "type": type}
        if category:
            params['category'] = category
        if unit_id:
            params['unitId'] = unit_id
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/deviceData",
                params=params,
                headers=self._get_headers(),
                timeout=60
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Get device data failed: {e}")
            raise

    def get_device_data_v2(self, date1: str, date2: str = None, category: str = None,
                           unit_id: str = None, type: str = "CUSTOM", jwt: str = None) -> Dict[str, Any]:
        """
        Get device data V2 (improved endpoint with date ranges).

        Args:
            date1: Start date in DD/MM/YYYY format
            date2: End date in DD/MM/YYYY format (optional)
            category: Category filter (e.g., SOURCE_CATEGORY, ENERGY_CATEGORY)
            unit_id: Specific unit ID
            type: DAY, CUSTOM, YEAR
            jwt: Optional JWT token

        Returns:
            Device data response
        """
        params = {"date1": date1, "type": type}
        if date2:
            params['date2'] = date2
        if category:
            params['category'] = category
        if unit_id:
            params['unitId'] = unit_id
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/deviceDataV2",
                params=params,
                headers=self._get_headers(),
                timeout=60
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Get device data V2 failed: {e}")
            raise

    def get_alerts(self, date: str, jwt: str = None) -> Dict[str, Any]:
        """
        Get alerts for a specific date.

        Args:
            date: Date in DD/MM/YYYY format
            jwt: Optional JWT token

        Returns:
            Alerts response with generalAlerts and offlineAlerts
        """
        params = {"date": date}
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/alerts",
                params=params,
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Get alerts failed: {e}")
            raise

    def get_alerts_date_range(self, start_date: str, end_date: str,
                              alert_type: str = None, jwt: str = None) -> Dict[str, Any]:
        """
        Get alerts for a date range.

        Args:
            start_date: Start date in DD/MM/YYYY format
            end_date: End date in DD/MM/YYYY format
            alert_type: Optional filter (e.g., 'offline', 'general')
            jwt: Optional JWT token

        Returns:
            Alerts response
        """
        params = {"startDate": start_date, "endDate": end_date}
        if alert_type:
            params['alert_type'] = alert_type
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/alerts/dateRange",
                params=params,
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Get alerts date range failed: {e}")
            raise

    def get_water_balance(self, date: str, jwt: str = None) -> Dict[str, Any]:
        """
        Get water balance data.

        Args:
            date: Date in DD/MM/YYYY format
            jwt: Optional JWT token

        Returns:
            Water balance response
        """
        params = {"date": date}
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/waterBalance",
                params=params,
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Get water balance failed: {e}")
            raise

    def get_reports_list(self, jwt: str = None) -> Dict[str, Any]:
        """
        Get available reports list.

        Args:
            jwt: Optional JWT token

        Returns:
            Reports list response
        """
        params = {}
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/reportsList",
                params=params,
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Get reports list failed: {e}")
            raise

    def download_report(self, report_type: str, service: str, date1: str,
                        format: str = 'pdf', date2: str = None,
                        unit_id: str = None, jwt: str = None) -> bytes:
        """
        Download a report file.

        Args:
            report_type: daily|monthly|hourly|granular
            service: water|energy|quality|level|borewell
            date1: Start date (DD/MM/YYYY)
            format: html|pdf|xlsx|csv
            date2: End date (optional)
            unit_id: Specific unit (optional)
            jwt: Optional JWT token

        Returns:
            File content as bytes
        """
        params = {
            'reportType': report_type,
            'service': service,
            'date1': date1,
            'reportFormat': format
        }
        if date2:
            params['date2'] = date2
        if unit_id:
            params['unitId'] = unit_id
        if jwt or self.access_token:
            params['jwt'] = jwt or self.access_token

        try:
            response = requests.get(
                f"{self.base_url}/api/user/report",
                params=params,
                headers=self._get_headers(),
                timeout=120
            )
            response.raise_for_status()
            return response.content

        except Exception as e:
            logger.error(f"Download report failed: {e}")
            raise


def get_aquagen_client(access_token: str = None, refresh_token: str = None) -> AquagenAPIClient:
    """
    Get an Aquagen API client instance.

    Args:
        access_token: Optional bearer token
        refresh_token: Optional refresh token

    Returns:
        AquagenAPIClient instance
    """
    return AquagenAPIClient(access_token, refresh_token)
