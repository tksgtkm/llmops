import asyncio
import io
from uuid import uuid4

from loguru import logger
from microsandbox import Sandbox

from src.models import DataThread
from src.modules import (
    describe_dataframe,
    execute_code,
    generate_code,
    generate_review,
    set_dataframe
)

PACKAGES = "pandas matplotlib seaborn scikit-learn"

async def programmer_node(
    data_file: str,
    user_request: str,
    process_id: str,
    model: str = "gpt-5.5",
    n_trial: int = 3,
    idx: int = 0
) -> tuple[int, list[DataThread]]:
    template_file = "src/prompts/describe_dataframe.jinja"
    with open(data_file, "rb") as fi:
        file_object = io.BytesIO(fi.read())
    data_info = describe_dataframe(file_object=file_object, template_file=template_file)
    data_threads: list[DataThread] = []
    async with await Sandbox.create(
        f"{process_id}-{idx}-{uuid4().hex}",
        image="python:3.12-slim",
        cpus=2,
        memory=1024,
        ephemeral=True
    ) as sandbox:
        install = await sandbox.shell(f"pip install -q {PACKAGES}", timeout=600)
        if not install.success:
            raise RuntimeError(f"pip install failed:\n{install.stderr_text}")

        with open(data_file, "rb") as fi:
            await set_dataframe(sandbox=sandbox, file_object=fi)
        for thread_id in range(n_trial):
            previous_thread = data_threads[-1] if data_threads else None
            response = await asyncio.to_thread(
                generate_code,
                data_info=data_info,
                user_request=user_request,
                previous_thread=previous_thread,
                model=model
            )
            program = response.content
            logger.info(program.model_dump_json())
            data_thread = await execute_code(
                sandbox,
                process_id=process_id,
                thread_id=thread_id,
                code=program.code,
                user_request=user_request
            )
            if data_thread.stdout:
                logger.debug(f"{data_thread.stdout=}")
            if data_thread.stderr:
                logger.warning(f"{data_thread.stderr=}")
            response = await asyncio.to_thread(
                generate_review,
                user_request=user_request,
                data_info=data_info,
                data_thread=data_thread,
                model=model
            )
            review = response.content
            logger.info(review.model_dump_json())

            data_thread.observation = review.observation
            data_thread.is_completed = review.is_completed
            data_threads.append(data_thread)

            if data_thread.is_completed:
                logger.success(f"{user_request=}")
                logger.success(f"{program.code=}")
                logger.success(f"{review.observation=}")
                break
    return idx, data_threads