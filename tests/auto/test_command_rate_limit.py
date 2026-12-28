"""Tests for per-command rate limiting middleware.

Tests verify:
- Command-specific limits are enforced
- Remaining count is accurate
- Reset time is correct
- Org overrides work
- Fallback to tier limits when no command limit registered
"""

import asyncio
import time

import pytest
from middleware.command_rate_limiter import (
    check_command_rate_limit,
    get_org_command_limit,
    register_command_limit,
    set_org_command_limit,
)


class TestCommandRateLimiter:
    """Test per-command rate limiting."""

    @pytest.mark.asyncio
    async def test_auth_login_limit(self):
        """AUTH.LOGIN should allow 5 attempts/min per user."""
        user_id = "user-123"
        org_id = "org-456"

        # First 5 attempts should succeed
        for i in range(5):
            allowed, remaining, _ = await check_command_rate_limit(
                user_id, org_id, "AUTH.LOGIN"
            )
            assert allowed, f"Attempt {i+1} should be allowed"
            assert remaining == 4 - i, f"Remaining should be {4-i} after attempt {i+1}"

        # 6th attempt should fail
        allowed, remaining, reset_at = await check_command_rate_limit(
            user_id, org_id, "AUTH.LOGIN"
        )
        assert not allowed, "6th login attempt should be rate limited"
        assert remaining == 0, "Remaining should be 0"
        assert reset_at > time.time(), "Reset time should be in the future"

    @pytest.mark.asyncio
    async def test_license_validate_limit(self):
        """LICENSE.VALIDATE should allow 10 attempts/min per org."""
        org_id = "org-789"
        user_id = "user-456"

        # First 10 attempts should succeed
        for i in range(10):
            allowed, remaining, _ = await check_command_rate_limit(
                user_id, org_id, "LICENSE.VALIDATE"
            )
            assert allowed, f"Validate attempt {i+1} should be allowed"
            assert remaining == 9 - i, f"Remaining should be {9-i}"

        # 11th attempt should fail
        allowed, remaining, _reset_at = await check_command_rate_limit(
            user_id, org_id, "LICENSE.VALIDATE"
        )
        assert not allowed, "11th validate should be rate limited"
        assert remaining == 0, "Remaining should be 0"

    @pytest.mark.asyncio
    async def test_license_activate_limit(self):
        """LICENSE.ACTIVATE should allow 1 attempt/min per user."""
        user_id = "user-111"
        org_id = "org-222"

        # First attempt should succeed
        allowed, remaining, _ = await check_command_rate_limit(
            user_id, org_id, "LICENSE.ACTIVATE"
        )
        assert allowed, "First activate should be allowed"
        assert remaining == 0, "Remaining should be 0 (limit is 1)"

        # Second attempt should fail
        allowed, remaining, _reset_at = await check_command_rate_limit(
            user_id, org_id, "LICENSE.ACTIVATE"
        )
        assert not allowed, "Second activate should be rate limited"
        assert remaining == 0, "Remaining should be 0"

    @pytest.mark.asyncio
    async def test_export_users_limit(self):
        """EXPORT.USERS should allow 2 attempts/min per org."""
        org_id = "org-333"
        user_id = "user-333"

        # First two attempts should succeed
        allowed, _remaining, _ = await check_command_rate_limit(
            user_id, org_id, "EXPORT.USERS"
        )
        assert allowed, "First export should be allowed"

        allowed, _remaining, _ = await check_command_rate_limit(
            user_id, org_id, "EXPORT.USERS"
        )
        assert allowed, "Second export should be allowed"

        # Third attempt should fail
        allowed, _remaining, _ = await check_command_rate_limit(
            user_id, org_id, "EXPORT.USERS"
        )
        assert not allowed, "Third export should be rate limited"

    @pytest.mark.asyncio
    async def test_different_users_have_separate_limits(self):
        """Different users should have separate rate limit buckets."""
        org_id = "org-444"

        # User 1: 5 login attempts
        for i in range(5):
            allowed, _, _ = await check_command_rate_limit(
                "user-1", org_id, "AUTH.LOGIN"
            )
            assert allowed, f"User 1 attempt {i+1} should be allowed"

        # User 2: should still have 5 attempts available
        for i in range(5):
            allowed, _, _ = await check_command_rate_limit(
                "user-2", org_id, "AUTH.LOGIN"
            )
            assert allowed, f"User 2 attempt {i+1} should be allowed"

        # User 2's 6th attempt should fail
        allowed, _, _ = await check_command_rate_limit(
            "user-2", org_id, "AUTH.LOGIN"
        )
        assert not allowed, "User 2's 6th attempt should fail"

    @pytest.mark.asyncio
    async def test_org_override(self):
        """Org-specific overrides should supersede default limits."""
        org_id = "org-555"
        user_id = "user-555"

        # Set org override: allow 20 validates/min instead of 10
        set_org_command_limit(org_id, "LICENSE.VALIDATE", 20, 60)

        # Should be able to do 20 (not 10)
        for i in range(20):
            allowed, _, _ = await check_command_rate_limit(
                user_id, org_id, "LICENSE.VALIDATE"
            )
            assert allowed, f"Attempt {i+1} should be allowed (org override)"

        # 21st should fail
        allowed, _, _ = await check_command_rate_limit(
            user_id, org_id, "LICENSE.VALIDATE"
        )
        assert not allowed, "21st attempt should fail (org override limit)"

    @pytest.mark.asyncio
    async def test_no_limit_registered_allows(self):
        """Commands without a registered limit should be allowed."""
        allowed, remaining, _ = await check_command_rate_limit(
            "user-666", "org-666", "UNKNOWN.COMMAND"
        )
        assert allowed, "Unknown command should be allowed"
        assert remaining == -1, "Remaining should be -1 (unlimited/unchecked)"

    @pytest.mark.asyncio
    async def test_anon_user_still_rate_limited(self):
        """Rate limit should apply even without user_id for org-level commands."""
        org_id = "org-777"

        # EXPORT.USERS is org-level
        allowed1, _, _ = await check_command_rate_limit(
            None, org_id, "EXPORT.USERS"
        )
        assert allowed1, "First export (anon) should be allowed"

        allowed2, _, _ = await check_command_rate_limit(
            None, org_id, "EXPORT.USERS"
        )
        assert allowed2, "Second export (anon) should be allowed"

        allowed3, _, _ = await check_command_rate_limit(
            None, org_id, "EXPORT.USERS"
        )
        assert not allowed3, "Third export (anon) should be rate limited"

    @pytest.mark.asyncio
    async def test_reset_after_window(self):
        """Rate limit should reset after the window expires."""
        user_id = "user-888"
        org_id = "org-888"

        # Make 1 LICENSE.ACTIVATE attempt (1/min limit)
        allowed1, _, reset_at = await check_command_rate_limit(
            user_id, org_id, "LICENSE.ACTIVATE"
        )
        assert allowed1, "First attempt should be allowed"

        # 2nd attempt should fail
        allowed2, _, _ = await check_command_rate_limit(
            user_id, org_id, "LICENSE.ACTIVATE"
        )
        assert not allowed2, "Second attempt should fail (within window)"

        # Simulate time passing (sleep until window expires)
        sleep_duration = (reset_at - time.time()) + 0.1
        if sleep_duration > 0 and sleep_duration < 70:  # Don't sleep > 70s in tests
            await asyncio.sleep(sleep_duration)

            # Should now be allowed again
            allowed3, _, _ = await check_command_rate_limit(
                user_id, org_id, "LICENSE.ACTIVATE"
            )
            assert allowed3, "Attempt should be allowed after window reset"


class TestCommandLimitRegistry:
    """Test the rate limit registry functions."""

    @pytest.mark.asyncio
    async def test_register_command_limit(self):
        """register_command_limit should add custom limits."""
        register_command_limit("CUSTOM.OPERATION", 7, 90)

        # Should now be enforced
        user_id = "user-999"
        org_id = "org-999"

        for i in range(7):
            allowed, _, _ = await check_command_rate_limit(
                user_id, org_id, "CUSTOM.OPERATION"
            )
            assert allowed, f"Attempt {i+1} should be allowed"

        allowed, _, _ = await check_command_rate_limit(
            user_id, org_id, "CUSTOM.OPERATION"
        )
        assert not allowed, "8th attempt should fail"

    @pytest.mark.asyncio
    async def test_get_org_command_limit(self):
        """get_org_command_limit should return set overrides."""
        org_id = "org-aaa"
        set_org_command_limit(org_id, "TEST.CMD", 100, 60)

        limit = get_org_command_limit(org_id, "TEST.CMD")
        assert limit == (100, 60), "Org limit should be returned"

        no_limit = get_org_command_limit(org_id, "NONEXISTENT.CMD")
        assert no_limit is None, "Nonexistent limit should return None"
