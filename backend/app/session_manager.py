"""
Session Manager for AquaGen AI Agent.
Thread-safe in-memory session store with TTL-based auto-cleanup.

All sessions live in memory — no disk I/O. Server restart = users re-login.
This is standard REST application behavior.
"""

import copy
import logging
import threading
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any

logger = logging.getLogger(__name__)

# Session TTL: auto-evict sessions older than this
_SESSION_TTL_HOURS = 5
# Cleanup interval: run lazy cleanup at most this often
_CLEANUP_INTERVAL_MINUTES = 30


class SessionManager:
    """Thread-safe in-memory session store with TTL auto-cleanup."""

    def __init__(self):
        """Initialize in-memory session store."""
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._active_profile: Optional[str] = None
        self._lock = threading.RLock()
        self._last_cleanup = datetime.now()
        logger.info("SessionManager initialized (in-memory storage)")

    def _maybe_cleanup(self) -> None:
        """Lazy TTL eviction — called inside lock. Runs at most every 30 minutes."""
        now = datetime.now()
        if (now - self._last_cleanup) < timedelta(minutes=_CLEANUP_INTERVAL_MINUTES):
            return

        self._last_cleanup = now
        ttl = timedelta(hours=_SESSION_TTL_HOURS)
        expired = []

        for sid, session in self._sessions.items():
            try:
                login_time = datetime.fromisoformat(session.get('loginTimestamp', now.isoformat()))
                if (now - login_time) > ttl:
                    expired.append(sid)
            except (ValueError, TypeError):
                expired.append(sid)

        for sid in expired:
            del self._sessions[sid]

        if expired:
            logger.info(f"SessionManager cleanup: evicted {len(expired)} expired sessions")

    def save_session(self, profile: str, login_response: Dict[str, Any], email: str = None) -> None:
        """
        Save a new session from login response.

        Args:
            profile: Profile identifier (session_id or email)
            login_response: Full response from /api/user/user/login endpoint
            email: Optional email parameter (backward compatibility)
        """
        if email is None:
            email = profile

        # Extract tokens (strip "Bearer " prefix if present)
        access_token = login_response.get('token', '').replace('Bearer ', '')
        refresh_token = login_response.get('refreshToken', '').replace('Bearer ', '')

        # Token expiry (4 hours from now)
        expires_at = (datetime.now() + timedelta(hours=4)).isoformat()

        # Extract units from services structure
        services_list = login_response.get('services', [])
        units = []
        for service in services_list:
            standard_category_id = service.get('standardCategoryId', 'UNKNOWN')
            for subcategory in service.get('subCategories', []):
                for unit in subcategory.get('units', []):
                    unit['standardCategoryId'] = standard_category_id
                    unit['subcategoryId'] = subcategory.get('id')
                    unit['subcategoryName'] = subcategory.get('displayName')
                    units.append(unit)

        category_units = login_response.get('categoryUnits', {})
        total_units = len(units)

        # Determine data scale
        if total_units < 10:
            data_scale = 'low'
        elif total_units <= 50:
            data_scale = 'medium'
        else:
            data_scale = 'high'

        # Extract enabled services
        services_dict = {}
        for service in services_list:
            service_name = service.get('displayName', '').lower().replace(' ', '_')
            services_dict[service_name] = service

        enabled_services = [s.get('displayName', '') for s in services_list]

        # Build session object
        session = {
            "profile": profile,
            "loginTimestamp": datetime.now().isoformat(),
            "tokens": {
                "accessToken": access_token,
                "refreshToken": refresh_token,
                "expiresAt": expires_at
            },
            "context": {
                "user": {
                    "userId": login_response.get('userId'),
                    "username": login_response.get('username'),
                    "email": login_response.get('email', email),
                    "role": 'user',
                    "permissions": login_response.get('permissions', [])
                },
                "industry": {
                    "industryId": login_response.get('industryId'),
                    "industryName": login_response.get('industryName'),
                    "sector": login_response.get('sector'),
                    "industryType": login_response.get('industryType'),
                    "timezone": 'Asia/Kolkata',
                    "logo": login_response.get('logo'),
                    "startDate": login_response.get('startDate')
                },
                "units": units,
                "services": services_dict,
                "servicesRaw": services_list,
                "categoryUnits": category_units,
                "reportsTab": login_response.get('reportsTab', []),
                "computed": {
                    "totalUnits": total_units,
                    "dataScale": data_scale,
                    "enabledServices": enabled_services,
                    "hasQuality": any('quality' in s.lower() for s in enabled_services),
                    "hasEnergy": any('energy' in s.lower() for s in enabled_services),
                    "hasWater": any('water' in s.lower() or 'flow' in s.lower() or 'source' in s.lower() for s in enabled_services)
                }
            },
            "webSocketUrl": login_response.get('webSocketUrl'),
            "botpressKey": login_response.get('botpressKey'),
            "subscription": login_response.get('subscription', {})
        }

        with self._lock:
            self._sessions[profile] = session
            self._active_profile = profile
            self._maybe_cleanup()

        logger.info(f"Session stored in memory for {profile} ({total_units} units)")

    def inject_session(self, profile: str, session_dict: Dict[str, Any]) -> None:
        """
        Directly store a pre-built session dict (for sandbox/testing use).
        Bypasses login_response parsing — caller provides the complete session.

        Args:
            profile: Profile identifier
            session_dict: Complete session dict with tokens, context, etc.
        """
        with self._lock:
            self._sessions[profile] = session_dict
            self._active_profile = profile

    def load_session(self, profile: str) -> Optional[Dict[str, Any]]:
        """
        Load a session by profile identifier.

        Returns a deep copy to prevent callers from mutating stored session.

        Args:
            profile: Profile identifier (session_id or email)

        Returns:
            Session dict copy or None if not found
        """
        with self._lock:
            session = self._sessions.get(profile)
            if session is None:
                return None
            return copy.deepcopy(session)

    def get_active_session(self) -> Optional[Dict[str, Any]]:
        """
        Get the currently active session.

        Returns:
            Session dict or None if no active session
        """
        with self._lock:
            if self._active_profile is None:
                return None
            return self.load_session(self._active_profile)

    def set_active_profile(self, profile: str) -> None:
        """
        Set the active profile.

        Args:
            profile: Profile identifier to set as active
        """
        with self._lock:
            self._active_profile = profile

    def list_profiles(self) -> List[Dict[str, Any]]:
        """
        List all available profiles.

        Returns:
            List of profile summaries
        """
        with self._lock:
            profiles = []
            for sid, session in self._sessions.items():
                profiles.append({
                    "email": session['profile'],
                    "username": session.get('context', {}).get('user', {}).get('username', ''),
                    "industry": session.get('context', {}).get('industry', {}).get('industryName', ''),
                    "industryId": session.get('context', {}).get('industry', {}).get('industryId', ''),
                    "loginTimestamp": session.get('loginTimestamp', ''),
                    "isActive": sid == self._active_profile
                })

            return sorted(profiles, key=lambda x: x['loginTimestamp'], reverse=True)

    def delete_profile(self, profile: str) -> bool:
        """
        Delete a profile.

        Args:
            profile: Profile identifier (session_id or email)

        Returns:
            True if deleted, False if not found
        """
        with self._lock:
            if profile not in self._sessions:
                return False

            del self._sessions[profile]

            if self._active_profile == profile:
                self._active_profile = None

            return True

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session (alias for delete_profile).

        Args:
            session_id: Session ID to delete

        Returns:
            True if deleted, False if not found
        """
        return self.delete_profile(session_id)

    def update_tokens(self, profile: str, access_token: str, refresh_token: str = None) -> None:
        """
        Update tokens for a session (after token refresh).

        Args:
            profile: Profile identifier (session_id or email)
            access_token: New access token
            refresh_token: New refresh token (optional)
        """
        with self._lock:
            session = self._sessions.get(profile)
            if not session:
                raise ValueError(f"Session not found for {profile}")

            session['tokens']['accessToken'] = access_token
            session['tokens']['expiresAt'] = (datetime.now() + timedelta(hours=4)).isoformat()

            if refresh_token:
                session['tokens']['refreshToken'] = refresh_token

    def is_token_expired(self, session: Dict[str, Any]) -> bool:
        """
        Check if the access token is expired.

        Args:
            session: Session dict

        Returns:
            True if expired (less than 5 minutes remaining), False otherwise
        """
        expires_at_str = session['tokens']['expiresAt']
        expires_at = datetime.fromisoformat(expires_at_str)
        return datetime.now() >= (expires_at - timedelta(minutes=5))

    def get_session_summary(self, session: Dict[str, Any]) -> str:
        """
        Get a human-readable summary of a session.

        Args:
            session: Session dict

        Returns:
            Formatted summary string
        """
        ctx = session['context']
        user = ctx['user']
        industry = ctx['industry']
        computed = ctx['computed']

        lines = [
            f"User: {user['username']} ({user.get('email', session['profile'])})",
            f"Industry: {industry['industryName']} ({industry['industryId']})",
            f"Sector: {industry.get('sector', 'Unknown')}",
            f"Timezone: {industry['timezone']}",
            f"Units: {computed['totalUnits']} ({computed['dataScale']} scale)",
            f"Services: {', '.join(computed['enabledServices'])}",
            f"Permissions: {', '.join(user['permissions']) if user['permissions'] else 'None'}",
            f"Login: {session['loginTimestamp'][:19].replace('T', ' ')}",
        ]

        expires_at = datetime.fromisoformat(session['tokens']['expiresAt'])
        time_remaining = expires_at - datetime.now()
        if time_remaining.total_seconds() > 0:
            hours = int(time_remaining.total_seconds() / 3600)
            minutes = int((time_remaining.total_seconds() % 3600) / 60)
            lines.append(f"Token expires: {hours}h {minutes}m")
        else:
            lines.append("Token expired - will auto-refresh on next API call")

        return "\n".join(lines)


# Singleton instance
_session_manager = None

def get_session_manager() -> SessionManager:
    """Get the singleton SessionManager instance."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
