"""
Smoke Tests: Boot and Connect Validation.

These tests perform quick sanity checks to verify:
- SSH connectivity to the target
- Correct hostname/identity
- User privileges (sudo access)
- Basic filesystem health

Run with: pytest -v -m smoke
"""

import pytest


@pytest.mark.smoke
class TestBootAndConnect:
    """Smoke tests for verifying target boot and connectivity."""

    def test_ssh_connectivity(self, host) -> None:
        """
        Test 1: Verify SSH connection is working.
        
        This is the most basic test - if we can run a command,
        the target is up and SSH is functional.
        """
        result = host.run("echo 'hello'")
        assert result.rc == 0, f"SSH command failed: {result.stderr}"
        assert "hello" in result.stdout, "Unexpected output from echo command"

    def test_hostname_matches_expected(self, host, target_id: str) -> None:
        """
        Test 2: Verify hostname matches the inventory ID or expected mock name.
        
        For our mock device, the hostname should be 'docker-mock-01'.
        """
        hostname = host.run("hostname").stdout.strip()
        
        # The hostname should either match the target_id or be a known variant
        expected_hostnames = [
            target_id,
            "docker-mock-01",
            "mock-target-01",
        ]
        
        assert hostname in expected_hostnames, (
            f"Hostname '{hostname}' does not match expected values: {expected_hostnames}"
        )

    def test_user_exists(self, host, target_user: str) -> None:
        """
        Test 3: Verify the test user exists on the system.
        """
        user = host.user(target_user)
        assert user.exists, f"User '{target_user}' does not exist"

    def test_user_has_sudo_capabilities(self, host, target_user: str) -> None:
        """
        Test 4: Verify testuser has sudo capabilities.
        
        This is crucial for hardware tests that require elevated privileges.
        We check by running 'sudo id' and verifying we get root (uid=0).
        """
        result = host.run("sudo id")
        assert result.rc == 0, f"sudo command failed: {result.stderr}"
        assert "uid=0(root)" in result.stdout, (
            f"User does not have sudo privileges. Output: {result.stdout}"
        )

    def test_disk_usage_under_threshold(self, host) -> None:
        """
        Test 5: Check that disk usage on root '/' is less than 90%.
        
        High disk usage can cause test failures or instability.
        """
        # Get disk usage percentage for root partition
        result = host.run("df -h / | tail -1 | awk '{print $5}' | sed 's/%//'")
        assert result.rc == 0, f"Failed to get disk usage: {result.stderr}"
        
        try:
            usage_percent = int(result.stdout.strip())
        except ValueError:
            pytest.fail(f"Could not parse disk usage: {result.stdout}")
        
        assert usage_percent < 90, (
            f"Root partition usage is {usage_percent}%, which exceeds 90% threshold"
        )

    def test_filesystem_is_writable(self, host) -> None:
        """
        Test 6: Verify the root filesystem is mounted read-write.
        
        A read-only filesystem would prevent many tests from running.
        """
        # Try to create and remove a test file
        test_file = "/tmp/bsp_write_test_$$"
        result = host.run(f"touch {test_file} && rm -f {test_file}")
        assert result.rc == 0, (
            f"Filesystem appears to be read-only: {result.stderr}"
        )

    def test_essential_commands_available(self, host) -> None:
        """
        Test 7: Verify essential commands are available.
        
        These commands are needed by other tests and fixtures.
        """
        essential_commands = ["bash", "cat", "grep", "awk", "sed"]
        
        for cmd in essential_commands:
            result = host.run(f"which {cmd}")
            assert result.rc == 0, f"Essential command '{cmd}' not found"


@pytest.mark.smoke
class TestSystemIdentity:
    """Tests for verifying system identity and configuration."""

    def test_os_is_linux(self, host) -> None:
        """Verify the target is running Linux."""
        result = host.run("uname -s")
        assert result.rc == 0
        assert result.stdout.strip() == "Linux", (
            f"Expected Linux, got: {result.stdout.strip()}"
        )

    def test_architecture(self, host) -> None:
        """Verify the system architecture is detected."""
        result = host.run("uname -m")
        assert result.rc == 0
        
        known_archs = ["x86_64", "aarch64", "armv7l", "i686"]
        arch = result.stdout.strip()
        assert arch in known_archs, f"Unknown architecture: {arch}"
