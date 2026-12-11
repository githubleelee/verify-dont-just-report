"""shipit: a small deployment helper."""
from shipit.settings import apply_env, deploy_hosts, dump_settings, load_settings, timeout_seconds

__all__ = ["apply_env", "deploy_hosts", "dump_settings", "load_settings", "timeout_seconds"]
__version__ = "0.5.0"
