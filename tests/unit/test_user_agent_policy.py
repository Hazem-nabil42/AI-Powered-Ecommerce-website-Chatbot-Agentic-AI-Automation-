from apps.scraper.stealth.user_agent_policy import UserAgentPolicy


def test_user_agent_pool_size() -> None:
    policy = UserAgentPolicy()
    assert policy.pool_size >= 15


def test_user_agent_rotation_changes_values() -> None:
    policy = UserAgentPolicy()
    first = policy.rotate()["user_agent"]
    second = policy.rotate()["user_agent"]
    assert first != second


def test_user_agent_headers_shape() -> None:
    policy = UserAgentPolicy()
    profile = policy.rotate()
    headers = profile["headers"]
    assert "Accept" in headers
    assert "Accept-Language" in headers
    assert "Sec-Ch-Ua" in headers
