PYTHON = python3
VENV = .venv
PIP = $(VENV)/bin/pip
ACTIVATE = source $(VENV)/bin/activate

# Cria o ambiente virtual
venv:
	$(PYTHON) -m venv $(VENV)

# Instala as dependências
install: venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt


# Inicia o servidor Prefect em background
server:
	prefect server start & \
	sleep 5  # espera o servidor inicializar

# Executa o fluxo principal
flow:
	python prefect_flow.py

# Executa o script de inserção
insert:
	$(VENV)/bin/python insert_geral.py

# Executa tudo: cria venv, instala deps, sobe servidor e roda scripts
start: install server flow insert

# Remove o ambiente virtual
clean:
	rm -rf $(VENV)
