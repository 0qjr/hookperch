from hookperch.limits import RateLimiter, group_address


def test_extra_requests_are_refused_until_the_window_moves():
    limiter = RateLimiter(maximum=2, window_seconds=60)
    results = [limiter.accept("192.0.2.1", now) for now in (0, 30, 40, 61, 62)]
    assert results == [True, True, False, True, False]


def test_each_address_has_its_own_count():
    limiter = RateLimiter(maximum=1, window_seconds=60)
    assert limiter.accept("192.0.2.1", 0)
    assert limiter.accept("192.0.2.2", 0)


def test_inactive_addresses_are_forgotten():
    limiter = RateLimiter(maximum=1, window_seconds=60)
    limiter.accept("192.0.2.1", 0)
    limiter.accept("192.0.2.2", 100)
    assert list(limiter.events) == ["192.0.2.2"]


def test_ipv6_addresses_of_one_network_share_a_count():
    assert group_address("2001:db8::1") == group_address("2001:db8::ffff")
    assert group_address("2001:db8::1") != group_address("2001:db8:0:1::1")
    assert group_address(None) == "unknown"
