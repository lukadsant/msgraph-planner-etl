# prefect_flow.py
import logging
from logging.handlers import RotatingFileHandler
import os
from prefect import flow, task
from insert_geral import main as run_insert

os.makedirs("/app/logs", exist_ok=True)

log_file = "/app/logs/worker.log"
max_log_size = 5 * 1024 * 1024  # 5 MB
backup_count = 5 #até 5 arquivos antigos

rotating_handler = RotatingFileHandler(
    log_file,
    maxBytes=max_log_size,
    backupCount=backup_count,
    encoding="utf-8"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    handlers=[
        rotating_handler,
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)

@task
def executar_insercao():
    logger.info("Iniciando execução do insert...")
    run_insert()
    logger.info("Execução finalizada.")
    
@flow(name="ELT Insert GERAL")
def fluxo_principal():
    logger.info("Fluxo iniciado.")
    executar_insercao()
    logger.info("Fluxo concluído.")

if __name__ == "__main__":
    fluxo_principal.serve(
        name="deployment-elt-geral",
        cron="0 * * * *",  
        # workers=["process"] 
    )