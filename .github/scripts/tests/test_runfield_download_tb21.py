import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from runfield_download_tb21 import export_tasks


class Registry:
    async def get_dataset_metadata(self, name):
        return SimpleNamespace(task_ids=[SimpleNamespace(name=f"task-{i}") for i in range(9)])

    async def download_dataset_files(self, metadata, *, output_dir):
        (output_dir / "metric.py").touch()


class DownloadTest(unittest.IsolatedAsyncioTestCase):
    async def test_export_bounds_archive_requests_and_preserves_dataset_files(self):
        class Client:
            async def download_tasks(self, *, task_ids, output_dir, export):
                if len(task_ids) > 4:
                    raise ConnectionError("too many simultaneous requests")
                for task in task_ids:
                    directory = output_dir / task.name
                    directory.mkdir()
                    (directory / "task.toml").touch()

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            await export_tasks(Registry(), Client(), dest)
            self.assertEqual(len(list(dest.glob("*/task.toml"))), 9)
            self.assertTrue((dest / "metric.py").is_file())

    async def test_partial_export_is_rejected(self):
        class Client:
            async def download_tasks(self, **kwargs):
                pass

        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(ValueError, "missing task definition"),
        ):
            await export_tasks(Registry(), Client(), Path(tmp))
