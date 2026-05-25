# JF Backup Manager

Aplicativo desktop para Windows Server 2019 focado em backups locais incrementais com Robocopy, agendamento via Task Scheduler, histórico em SQLite e alertas por Telegram.

## Escopo desta versão

Esta entrega prioriza um MVP funcional e extensível com:

- Dashboard com visão dos backups diário e semanal
- Configuração de origem, destinos, horários, retenção de logs e modo espelho
- Execução manual de backup diário e semanal
- Geração automática de `.bat`
- Agendamento com `schtasks`
- Histórico e alertas em SQLite
- Leitura básica de logs do Robocopy
- Alertas e teste de integração com Telegram
- Relatórios com exportação CSV
- Tema claro, escuro e automático

## Estrutura

```text
jf_backup_manager/
├── main.py
├── app/
│   ├── ui/
│   │   ├── backup_view.py
│   │   ├── dashboard.py
│   │   ├── history_view.py
│   │   ├── logs_view.py
│   │   ├── reports_view.py
│   │   ├── schedule_view.py
│   │   ├── settings.py
│   │   └── telegram_view.py
│   ├── core/
│   │   ├── backup_service.py
│   │   ├── disk_service.py
│   │   ├── log_parser.py
│   │   ├── robocopy_service.py
│   │   ├── scheduler_service.py
│   │   ├── telegram_service.py
│   │   └── validation_service.py
│   ├── database/
│   │   ├── database.py
│   │   └── repositories.py
│   └── utils/
│       ├── constants.py
│       ├── helpers.py
│       └── paths.py
├── data/
├── logs/
├── scripts/
│   ├── backup_diario.bat
│   ├── backup_semanal_dropbox.bat
│   └── build_exe.ps1
└── requirements.txt
```

## Requisitos

- Windows Server 2019
- Python 3.11 ou superior
- Robocopy disponível no sistema
- Permissão para criar tarefas no Agendador do Windows
- Internet apenas se os alertas por Telegram forem usados

## Instalação

1. Copie a pasta do projeto para `C:\APP_JF_Backup_Manager`.
2. Abra PowerShell como administrador.
3. Entre na pasta do projeto.
4. Crie um ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

5. Instale as dependências:

```powershell
pip install -r requirements.txt
```

## Execução

```powershell
.\.venv\Scripts\python.exe .\main.py
```

## Fluxo recomendado

1. Abra o aplicativo.
2. Configure origem, destino diário, destino semanal e pasta de logs.
3. Informe horários e retenção.
4. Valide os caminhos.
5. Configure o Telegram, se desejar.
6. Salve as configurações.
7. Gere os `.bat`.
8. Crie os agendamentos.
9. Acompanhe o Dashboard, Histórico, Logs e Relatórios.

## Task Scheduler

O sistema cria as tarefas abaixo:

- `JF Backup Diario`
- `JF Backup Semanal Dropbox`

Os scripts `.bat` são regenerados sempre que as configurações são salvas ou quando o usuário solicita a geração manual.

## Observações de segurança

- O modo espelho usa `/MIR` e fica desativado por padrão.
- Sem o modo espelho, arquivos removidos na origem não são apagados automaticamente no destino.
- O token do Telegram ainda está armazenado em texto simples no SQLite nesta versão.
  Melhoria futura recomendada: criptografia local usando DPAPI do Windows.

## Empacotamento em EXE

Use o script:

```powershell
.\scripts\build_exe.ps1
```

O executável será gerado em `dist\JF Backup Manager\`.

## Banco SQLite

O banco é criado automaticamente em:

```text
data\backup_manager.db
```

Tabelas principais:

- `configuracoes`
- `execucoes_backup`
- `alertas`

## Limitações conhecidas do MVP

- O parser de log do Robocopy cobre principalmente o formato resumido mais comum.
- Não há criptografia do token do Telegram nesta primeira versão.
- Não há testes automatizados ainda porque o ambiente atual não disponibiliza Python ativo para execução local.
