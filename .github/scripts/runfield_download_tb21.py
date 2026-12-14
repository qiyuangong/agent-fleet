"""Export Terminal-Bench from one Harbor dataset revision in small batches."""

import asyncio
import sys
from pathlib import Path

DATASET = "terminal-bench/terminal-bench-2-1@latest"


async def export_tasks(registry, client, destination: Path, batch_size=4):
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("export directory must be empty")
    metadata = await registry.get_dataset_metadata(DATASET)
    tasks = metadata.task_ids
    if not tasks or len({task.name for task in tasks}) != len(tasks):
        raise ValueError("empty or duplicate Terminal-Bench task list")

    # Harbor 0.18 otherwise multiplexes up to 100 archive requests over HTTP/2.
    for start in range(0, len(tasks), batch_size):
        batch = tasks[start:start + batch_size]
        await client.download_tasks(
            task_ids=batch, output_dir=destination, export=True,
        )
        print(f"Downloaded {start + len(batch)}/{len(tasks)} tasks", flush=True)
    await registry.download_dataset_files(metadata, output_dir=destination)
    for task in tasks:
        if not (destination / task.name / "task.toml").is_file():
            raise ValueError(f"missing task definition: {task.name}")


if __name__ == "__main__":
    from harbor.registry.client.package import PackageDatasetClient
    from harbor.tasks.client import TaskClient

    asyncio.run(export_tasks(PackageDatasetClient(), TaskClient(), Path(sys.argv[1])))
