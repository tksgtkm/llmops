import io
import sys
import asyncio
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from microsandbox import Sandbox
from loguru import logger

root_dir = Path(__file__).resolve().parents[1]
sys.path.append(str(root_dir))

from src.modules import (
    describe_dataframe,
    execute_code,
    generate_review,
    set_dataframe,
)

load_dotenv()

async def main() -> None:
    process_id = "07_generate_review"
    data_path = "data/sample.csv"
    template_file = "src/prompts/generate_review.jinja"
    user_request = "データのフレームサイズを確認する"

    with open(data_path, "rb") as fi:
        file_object = io.BytesIO(fi.read())
    data_info = describe_dataframe(file_object=file_object, template_file=template_file)

    async with await Sandbox.create(
        f"{process_id}-{uuid4().hex}",
        image="python:3.12-slim",
        cpus=2,
        memory=1024,
        ephemeral=True
    ) as sandbox:
        
        install = await sandbox.shell("pip install -q pandas", timeout=300)
        if not install.success:
            raise RuntimeError(f"pip install failed:\n{install.stderr_text}")

        with open(data_path, "rb") as fi:
            await set_dataframe(
                sandbox=sandbox,
                file_object=fi
            )

        data_thread = await execute_code(
            process_id=process_id,
            thread_id=0,
            sandbox=sandbox,
            user_request=user_request,
            code="print(df.shape)"
        )

    response = generate_review(
        user_request=user_request,
        data_info=data_info,
        data_thread=data_thread,
    )

    review = response.content
    logger.info(review.model_dump_json(indent=4))

if __name__ == "__main__":
    asyncio.run(main())