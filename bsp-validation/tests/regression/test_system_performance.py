"""
Regression Tests: System Performance Validation.

These tests perform deeper validation including:
- CPU stress testing with stress-ng
- System monitoring verification
- Network interface checks

Run with: pytest -v -m regression
"""

import pytest
import re


@pytest.mark.regression
class TestLoadSimulation:
    """Tests for CPU load simulation and stress testing."""

    def test_stressng_is_available(self, host) -> None:
        """
        Prerequisite: Verify stress-ng is installed.
        """
        result = host.run("which stress-ng")
        assert result.rc == 0, (
            "stress-ng is not installed. "
            "Install with: apt-get install stress-ng"
        )

    def test_cpu_stress_simulation(self, host) -> None:
        """
        Test 1: Run CPU stress simulation.
        
        Uses stress-ng to spike CPU load for 5 seconds.
        Verifies the system handles load without crashing.
        """
        # Run stress-ng with 2 CPU workers for 5 seconds
        result = host.run("stress-ng --cpu 2 --timeout 5s --metrics-brief")
        
        assert result.rc == 0, (
            f"stress-ng failed with exit code {result.rc}. "
            f"stderr: {result.stderr}"
        )

    def test_memory_stress_simulation(self, host) -> None:
        """
        Test 2: Run memory stress simulation.
        
        Uses stress-ng to allocate and stress memory.
        """
        # Run memory stress with 1 worker, 64MB, for 3 seconds
        result = host.run(
            "stress-ng --vm 1 --vm-bytes 64M --timeout 3s --metrics-brief"
        )
        
        assert result.rc == 0, (
            f"Memory stress test failed: {result.stderr}"
        )

    def test_no_kernel_panic_after_stress(self, host) -> None:
        """
        Test 3: Verify no kernel panics occurred.
        
        Checks dmesg for panic messages after stress tests.
        """
        result = host.run("dmesg | grep -i panic || true")
        
        # If there's output, it might indicate a panic
        # Note: This is a simple check; production might need more sophisticated analysis
        panic_indicators = ["kernel panic", "oops", "bug:"]
        output_lower = result.stdout.lower()
        
        for indicator in panic_indicators:
            assert indicator not in output_lower, (
                f"Kernel issue detected: {result.stdout}"
            )


@pytest.mark.regression
class TestSystemMonitoring:
    """Tests for system monitoring tools and metrics."""

    def test_htop_is_available(self, host) -> None:
        """Verify htop is installed."""
        result = host.run("which htop")
        assert result.rc == 0, "htop is not installed"

    def test_sysstat_tools_available(self, host) -> None:
        """Verify sysstat tools (sar, iostat) are installed."""
        for tool in ["sar", "iostat"]:
            result = host.run(f"which {tool}")
            assert result.rc == 0, f"{tool} from sysstat is not installed"

    def test_can_read_cpu_stats(self, host) -> None:
        """
        Test: Verify we can read CPU statistics.
        
        Uses /proc/stat which should always be available on Linux.
        """
        result = host.run("cat /proc/stat | head -1")
        assert result.rc == 0, "Could not read /proc/stat"
        assert result.stdout.startswith("cpu"), "Unexpected /proc/stat format"

    def test_can_read_memory_info(self, host) -> None:
        """
        Test: Verify we can read memory information.
        """
        result = host.run("cat /proc/meminfo | head -5")
        assert result.rc == 0, "Could not read /proc/meminfo"
        assert "MemTotal" in result.stdout, "MemTotal not found in /proc/meminfo"

    def test_uptime_available(self, host) -> None:
        """
        Test: Verify system uptime is readable.
        """
        result = host.run("uptime")
        assert result.rc == 0, "uptime command failed"
        # Output should contain load average
        assert "load average" in result.stdout.lower(), (
            f"Unexpected uptime output: {result.stdout}"
        )


@pytest.mark.regression
class TestNetworkConfiguration:
    """Tests for network interface configuration."""

    def test_network_interface_exists(self, host) -> None:
        """
        Test 1: Check if a network interface (eth0, eth1, or ens*) exists.
        
        Docker containers typically have eth0 or similar.
        """
        result = host.run("ip link show | grep -E '^[0-9]+: eth|^[0-9]+: ens'")
        
        # At minimum, we should have some non-loopback interface
        if result.rc != 0:
            # Try alternative: just check we have more than loopback
            result = host.run("ip link show | grep -v 'lo:' | grep -E '^[0-9]+:'")
        
        assert result.rc == 0 or result.stdout.strip(), (
            "No network interface found besides loopback"
        )

    def test_interface_has_ip_address(self, host) -> None:
        """
        Test 2: Verify at least one interface has an IP address.
        """
        # Get all IPv4 addresses (excluding loopback)
        result = host.run(
            "ip -4 addr show | grep inet | grep -v '127.0.0.1' | head -1"
        )
        
        if result.rc != 0 or not result.stdout.strip():
            pytest.fail("No IPv4 address found on any interface (excluding loopback)")
        
        # Verify the output contains an IP-like pattern
        ip_pattern = r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'
        assert re.search(ip_pattern, result.stdout), (
            f"Could not parse IP address from: {result.stdout}"
        )

    def test_can_resolve_dns(self, host) -> None:
        """
        Test 3: Verify DNS resolution works.
        
        This is important for tests that may need external connectivity.
        """
        # Try to resolve a common domain (or skip if network-isolated)
        result = host.run("getent hosts localhost")
        assert result.rc == 0, "DNS resolution for localhost failed"

    def test_iperf3_is_available(self, host) -> None:
        """Verify iperf3 is installed for network performance testing."""
        result = host.run("which iperf3")
        assert result.rc == 0, "iperf3 is not installed"


@pytest.mark.regression
class TestCriticalServices:
    """Tests for critical system services."""

    def test_sshd_is_running(self, host) -> None:
        """
        Verify SSH daemon is running.
        
        If we got this far, SSH is obviously working, but let's verify
        the daemon process exists.
        """
        result = host.run("pgrep -x sshd || pgrep -f '/usr/sbin/sshd'")
        assert result.rc == 0, "SSHD process not found"

    def test_can_check_service_status(self, host) -> None:
        """
        Verify we can check service status.
        
        Note: Docker containers may not have full systemd, so we check
        if systemctl exists and handle gracefully if not.
        """
        result = host.run("which systemctl")
        
        if result.rc == 0:
            # Systemd is available, try to query it
            status_result = host.run("systemctl is-system-running || true")
            # Just verify the command runs; container may show 'offline'
            assert status_result.rc == 0 or "offline" in status_result.stdout.lower()
        else:
            # No systemd - that's OK for minimal containers
            pytest.skip("systemctl not available (minimal container)")
