"""NovaOS 3, step 1: the start time shown in About NovaOS (systemd-analyze time)."""

from novaos.common import sysinfo

UEFI = ("Startup finished in 6.021s (firmware) + 3.014s (loader) + 2.170s (kernel) + 11.394s (userspace) = 22.600s \n"
        "graphical.target reached after 11.284s in userspace.\n")
LONG = ("Startup finished in 1.402s (kernel) + 1min 2.345s (initrd) + 945ms (userspace) = 1min 4.692s\n"
        "multi-user.target reached after 945ms in userspace.\n")


def test_parse_seconds():
    assert sysinfo.parse_seconds("12.4s") == 12.4
    assert abs(sysinfo.parse_seconds("1min 2.345s") - 62.345) < 1e-9
    assert sysinfo.parse_seconds("945ms") == 0.945
    assert sysinfo.parse_seconds("nothing") is None


def test_parse_boot_time():
    p = sysinfo.parse_boot_time(UEFI)
    assert p["firmware"] == 6.021 and p["loader"] == 3.014 and p["kernel"] == 2.17 and p["userspace"] == 11.394
    assert p["total"] == 22.6 and p["graphical"] == 11.284
    q = sysinfo.parse_boot_time(LONG)
    assert abs(q["initrd"] - 62.345) < 1e-9 and abs(q["total"] - 64.692) < 1e-9 and "graphical" not in q
    # right after the start systemd-analyze says it is not finished yet
    assert sysinfo.parse_boot_time("Bootup is not yet finished (org.freedesktop.systemd1.Manager.FinishTimestampMonotonic=0).") == {}


def test_boot_text():
    import pytest

    about = pytest.importorskip("novaos.about.main")
    text = about.boot_text(sysinfo.parse_boot_time(UEFI))
    # login screen: firmware + loader + kernel + graphical = 22.489 s
    assert "22" in text and ("22.5" in text or "22,5" in text)
    assert about.boot_text({}) != ""


def test_parse_blame():
    text = ("     8.512s NetworkManager-wait-online.service\n"
            "1min 2.012s fwupd-refresh.service\n"
            "      945ms ufw.service\n"
            "       12ms sys-kernel-config.mount\n")
    rows = sysinfo.parse_blame(text, limit=3)
    assert [u for _, u in rows] == ["fwupd-refresh.service", "NetworkManager-wait-online.service", "ufw.service"]
    assert rows[0][0] == 62.012
