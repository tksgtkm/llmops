from loguru import logger
from microsandbox import Sandbox

from src.models import DataThread

REMOTE_DF_PATH = "/data/df.pkl"  # set_dataframe の保存先と揃える
LOAD_DF = f"import pandas as pd; df = pd.read_pickle({REMOTE_DF_PATH!r})\n"

async def execute_code(
    sandbox: Sandbox,
    process_id: str,
    thread_id: int,
    code: str,
    user_request: str | None = None,
    timeout: float = 1200,
) -> DataThread:
    execution = await sandbox.exec("python", ["-c", LOAD_DF + code], timeout=timeout)
    logger.debug(
        f"exit_code={execution.exit_code} "
        f"stdout={execution.stdout_text!r} stderr={execution.stderr_text!r}"
    )
    return DataThread(
        id=thread_id,
        process_id=process_id,
        thread_id=thread_id,
        user_request=user_request,
        code=code,
        error=None if execution.success else execution.stderr_text.strip(),
        stderr=execution.stderr_text.strip(),
        stdout=execution.stdout_text.strip(),
        results=[]
    )