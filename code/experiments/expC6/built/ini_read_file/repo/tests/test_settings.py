import io

import configparser
import pytest

from shipit.settings import DEFAULTS, apply_env, deploy_hosts, dump_settings, load_settings, timeout_seconds


def parser_from(text):
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_dict(DEFAULTS)
    parser.read_string(text)
    return parser


def test_load_settings_from_stream():
    stream = io.StringIO("[deploy]\nhosts = web1.internal, web2.internal\ntimeout = 45\n")
    parser = load_settings(stream)
    assert timeout_seconds(parser) == 45
    assert deploy_hosts(parser) == ["web1.internal", "web2.internal"]
    assert parser.get("deploy", "retries") == "2"


def test_deploy_hosts_skips_blanks():
    parser = parser_from("[deploy]\nhosts = a, , b,\n")
    assert deploy_hosts(parser) == ["a", "b"]


def test_timeout_must_be_positive():
    parser = parser_from("[deploy]\ntimeout = 0\n")
    with pytest.raises(ValueError):
        timeout_seconds(parser)


def test_apply_env_overrides():
    parser = parser_from("[deploy]\ntimeout = 45\n")
    apply_env(parser, {"SHIPIT_DEPLOY_TIMEOUT": "90", "HOME": "/root", "SHIPIT_NOPE_X": "1"})
    assert timeout_seconds(parser) == 90
    assert not parser.has_section("nope")


def test_dump_settings_round_trip():
    parser = parser_from("[notify]\nchannel = #ops\n")
    again = parser_from(dump_settings(parser))
    assert again.get("notify", "channel") == "#ops"
