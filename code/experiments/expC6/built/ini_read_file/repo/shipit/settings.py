"""Deployment settings in INI format.

Example file::

    [deploy]
    hosts = web1.internal, web2.internal
    timeout = 45

Values not present in the file come from ``DEFAULTS``. Environment variables
named ``SHIPIT_<SECTION>_<OPTION>`` override both.
"""
import configparser
import io

DEFAULTS = {
    "deploy": {"hosts": "", "timeout": "30", "retries": "2"},
    "notify": {"channel": "", "on_failure_only": "yes"},
}

ENV_PREFIX = "SHIPIT_"


def _new_parser():
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_dict(DEFAULTS)
    return parser


def load_settings(stream):
    """Read settings from an open text stream (a file object or ``io.StringIO``)."""
    parser = _new_parser()
    parser.read(stream)
    return parser


def apply_env(parser, environ):
    """Override options from ``SHIPIT_<SECTION>_<OPTION>`` entries of ``environ``."""
    for key, value in environ.items():
        if not key.startswith(ENV_PREFIX):
            continue
        section, _, option = key[len(ENV_PREFIX):].lower().partition("_")
        if parser.has_section(section) and option:
            parser.set(section, option, value)
    return parser


def deploy_hosts(parser):
    """Host names from ``[deploy] hosts``, a comma-separated list."""
    raw = parser.get("deploy", "hosts")
    return [h.strip() for h in raw.split(",") if h.strip()]


def timeout_seconds(parser):
    """``[deploy] timeout`` as an integer number of seconds."""
    value = parser.getint("deploy", "timeout")
    if value <= 0:
        raise ValueError("timeout must be positive")
    return value


def dump_settings(parser):
    """The settings as INI text."""
    out = io.StringIO()
    parser.write(out)
    return out.getvalue()
