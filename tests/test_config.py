from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from slurm_bridge.config import ConfigError, load_config


class ConfigTests(unittest.TestCase):
    def test_loads_minimal_config(self) -> None:
        with TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "bridge.toml"
            config_path.write_text(
                """
[cluster]
name = "local-test"
host = "login.example.edu"
remote_root = "$SCRATCH/slurm-bridge"
""".strip()
                + "\n",
                encoding="utf-8",
            )

            config = load_config(config_path)

            self.assertEqual(config.cluster.name, "local-test")
            self.assertEqual(config.cluster.host, "login.example.edu")
            self.assertEqual(config.auth.kind, "ssh")
            self.assertTrue(config.receipts_dir.is_absolute())

    def test_rejects_unknown_auth_kind(self) -> None:
        with TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "bridge.toml"
            config_path.write_text(
                """
[cluster]
name = "bad"
host = "login.example.edu"
remote_root = "$SCRATCH/slurm-bridge"

[auth]
kind = "magic"
""".strip()
                + "\n",
                encoding="utf-8",
            )

            with self.assertRaises(ConfigError):
                load_config(config_path)


if __name__ == "__main__":
    unittest.main()
