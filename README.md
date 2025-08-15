---
### Documentação Técnica: Sistema de ETL para o Microsoft Planner
---
#### 1. Visão Geral do Projeto

Este sistema foi desenvolvido para realizar um processo de ELT (Extract, Load, Transform) de tarefas do Microsoft Planner para um banco de dados relacional. A coleta de dados é feita através da API do Microsoft Graph, e a rotina de execução é orquestrada pela ferramenta  **Prefect** , garantindo um controle robusto de agendamento, monitoramento e log.

#### 2. Pré-requisitos e Configuração

Para que o sistema funcione corretamente, é necessário registrar uma aplicação no Azure Active Directory para obter as credenciais de acesso à API do Microsoft Graph.

##### 2.1. Registro da Aplicação no Azure

O registro da aplicação concede as permissões necessárias para acessar os dados do Planner.

* **Acesse o Portal do Azure** : [https://portal.azure.com/](https://www.google.com/search?q=https://portal.azure.com/)
* **Navegue até a seção de `Azure Active Directory` -> `Registros de aplicativo`** .
* **Registro da Aplicação** : A aplicação utilizada por este sistema é `myapp-plannerAutomation`, com o seguinte ID: `2f56c3de-0030-4564-bc01-f9902a4f2148`.
* **Tipo de Aplicação** : Este registro foi configurado para ser uma aplicação do tipo  **Daemon** , o que significa que ele opera em segundo plano sem a necessidade de interação do usuário final para autenticação.

##### 2.2. Permissões de API

É crucial conceder as permissões de API de forma cautelosa para garantir a segurança dos dados. As permissões delegadas necessárias para este programa são:

* `Task.read.All`: Permite a leitura de todas as tarefas e listas de tarefas de todos os usuários.
* `User.Read.All`: Permite a leitura do perfil completo de todos os usuários.

##### 2.3. Arquivo de Credenciais (`.env`)

Após o registro, salve as credenciais e os IDs dos planos em um arquivo `.env` na raiz do projeto. Isso garante que as informações sensíveis não sejam expostas no código.

**Snippet de código**

```
TENANT_ID="seu_tenant_id_aqui"
CLIENT_ID="seu_client_id_aqui"
CLIENT_SECRET="seu_client_secret_aqui"
PLAN_IDS="planid1,planid2,planid3"
```

* `TENANT_ID`: Identificador do seu diretório (tenant).
* `CLIENT_ID`: ID da aplicação (cliente) registrada.
* `CLIENT_SECRET`: Segredo da aplicação.
* `PLAN_IDS`: Uma lista de IDs dos planos do Planner que você deseja processar, separados por vírgula.

---

#### 3. Estrutura e Componentes do Sistema

* **`msgraph_auth.py`** : Responsável por gerar e gerenciar o token de acesso (Bearer token) necessário para se autenticar na API do Microsoft Graph, usando as credenciais do `.env`.
* **`msgraph_utils.py`** : Realiza a **extração** e **transformação** dos dados. Ele se conecta à API do Microsoft Graph, coleta as tarefas dos `PLAN_IDS` configurados e formata esses dados em um formato padronizado pronto para a inserção no banco de dados.
* **`insert_geral.py`** : Gerencia a conexão com o banco de dados e a etapa de **carregamento** (Load). Ele limpa as tabelas existentes e insere os dados transformados pelo `msgraph_utils.py`, garantindo a integridade e a consistência das informações.
* **`plannerschema.sql`** : Contém o schema SQL para a criação de todas as tabelas necessárias no banco de dados. É um pré-requisito para a execução do sistema.

---

#### 4. Execução e Orquestração

* **Execução Manual** : Para testes e validação local, é possível executar a lógica de ETL diretamente através do comando `python insert_geral.py`. No entanto, esta não é a forma recomendada para a operação em produção, pois não oferece controle de agendamento e logs.
* **Orquestração com Prefect** : Para automatizar a rotina de forma robusta, o sistema utiliza o Prefect. A rotina é definida no arquivo `prefect_flow.py`, que:
* Envolve a lógica do `insert_geral.py` em uma `task`.
* Define um `flow` que executa esta `task`.
* Utiliza um `deployment` com uma expressão cron para agendar a execução periódica do `flow`.

ele utiliza o cron, então é necessário configurar o tempo adequado

###### A cada 5 minutos

cron="*/5 * * * *"  # Executa: 00:00, 00:05, 00:10, 00:15...

###### A cada hora (no minuto 0)

cron="0 * * * *"   # Executa: 00:00, 01:00, 02:00, 03:00...

###### A cada 2 horas

cron="0 */2 * * *" # Executa: 00:00, 02:00, 04:00, 06:00...

###### A cada 30 minutos

cron="0,30 * * * *" # Executa: 00:00, 00:30, 01:00, 01:30...

###### Todo dia às 14h30

cron="30 14 * * *" # Executa: 14:30 todos os dias

###### De segunda a sexta às 9h

cron="0 9 * * 1-5" # Executa: 09:00 de segunda a sexta

###### A cada 15 minutos durante horário comercial

cron="*/15 9-17 * * 1-5" # 09:00-17:45, seg-sex

Com esta abordagem, o sistema acaba sendo autônomo, com registro detalhado de execuções e a flexibilidade de alterar agendamentos ou rotinas de forma centralizada.

#### 5. Comandos Úteis

docker-compose down -v

docker compose up -d --build



importcertifi

print(certifi.where())
