<div align="center">
  <img src="assets/zelia-wordmark-blue.svg" alt="ZÉLIA" width="230">

  <h1>ZELIA Audio Studio</h1>

  <p>Estúdio de áudio contextual da plataforma ZÉLIA</p>
</div>

# ZELIA Audio Studio

Aplicação independente para desenvolvimento, testes e geração de mensagens de áudio do módulo contextual da ZELIA.

A arquitetura separa a aplicação principal do processamento de áudio:

- **Aplicação local:** interface web, API, catálogo de vozes e 16 presets contextuais.
- **Worker remoto:** serviço de inferência com Qwen3-TTS executado em GPU no RunPod.
- **Comunicação:** requisições HTTP autenticadas entre a aplicação e o worker.

## 1. Estrutura do projeto

- `app/`: API FastAPI, configurações e catálogo dos 16 presets.
- `engine/`: serviço de geração, gerenciamento de vozes e áudios.
- `web/`: interface web do Audio Studio.
- `workers/qwen_worker/`: worker remoto responsável pela inferência com Qwen3-TTS.
- `engine/generated/`: amostras de áudio geradas.
- `engine/references/`: áudios de referência mantidos localmente.
- `requirements.txt`: dependências da aplicação principal.
- `requirements-runpod.txt`: dependências do worker remoto.
- `run_worker.sh`: inicialização do worker.

## 2. Arquitetura de execução

O fluxo de geração funciona da seguinte maneira:

1. O usuário seleciona uma voz ou preset na interface.
2. A aplicação local valida os dados e as permissões de clonagem.
3. A API envia o áudio de referência e os parâmetros ao worker remoto.
4. O worker utiliza o Qwen3-TTS para gerar o áudio na GPU.
5. O áudio WAV retorna à aplicação.
6. A aplicação disponibiliza o resultado e realiza a limpeza do arquivo temporário.

O modelo é carregado uma única vez durante a execução do worker. O serviço utiliza um único processo de inferência para evitar múltiplas instâncias do modelo na GPU.

## 3. Requisitos

### Aplicação local

- Python 3.12 recomendado.
- Ambiente virtual Python.
- Acesso à internet para comunicação com o worker remoto.

### Worker remoto

- Ambiente com GPU NVIDIA e suporte a CUDA.
- Python compatível com as dependências do Qwen3-TTS.
- Dependências de `requirements-runpod.txt`.
- Token de autenticação compartilhado com a aplicação principal.

## 4. Instalação da aplicação local

Clone o repositório e acesse a pasta:

```bash
git clone <URL_DO_REPOSITORIO>
cd ZELIA-Audio-Studio
```

Crie e ative o ambiente virtual:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Configure o ambiente:

```bash
cp .env.example .env
```

Edite o arquivo `.env` com os parâmetros necessários.

### Variáveis da aplicação

| Variável | Descrição |
|---|---|
| `APP_ENV` | Ambiente de execução: development, testing ou production. |
| `AUDIO_WORKER_URL` | URL pública do worker remoto. |
| `AUDIO_WORKER_TOKEN` | Token de autenticação do worker. |
| `API_SECRET_KEY` | Chave de autenticação da API local. |
| `AUDIO_WORKER_CONNECT_TIMEOUT_SECONDS` | Tempo limite de conexão. |
| `AUDIO_WORKER_READ_TIMEOUT_SECONDS` | Tempo limite de leitura da resposta. |
| `AUDIO_WORKER_WRITE_TIMEOUT_SECONDS` | Tempo limite de envio. |
| `AUDIO_WORKER_MAX_UPLOAD_BYTES` | Limite de tamanho do áudio enviado. |
| `AUDIO_WORKER_MAX_RESPONSE_BYTES` | Limite de tamanho da resposta. |
| `TTS_MODEL_ID` | Identificador do modelo Qwen3-TTS. |
| `TTS_LANGUAGE` | Idioma utilizado na geração. |

Modelo padrão:

```text
Qwen/Qwen3-TTS-12Hz-1.7B-Base
```

## 5. Configuração do catálogo de vozes

O arquivo `engine/voices.json` contém o catálogo real de vozes e não deve ser versionado.

Na primeira configuração:

```bash
cp engine/voices.example.json engine/voices.json
```

Edite o arquivo para cadastrar as vozes utilizadas no ambiente local.

Os áudios de referência devem ficar em `engine/references/`, respeitando os caminhos definidos no catálogo.

O catálogo de exemplo utiliza registros fictícios. Cada colaborador deve configurar seu próprio catálogo e disponibilizar localmente os áudios necessários.

### Campos do catálogo

- `voice_id`: identificador único da voz.
- `name`: nome de exibição.
- `persona`: descrição do perfil da voz.
- `relationship`: contexto ou relação associada.
- `reference_audio`: caminho do áudio de referência.
- `generated_audio`: caminho destinado ao áudio gerado.
- `reference_text`: transcrição do áudio de referência.
- `authorized_for_voice_cloning`: indica se existe autorização para clonagem.
- `x_vector_only_mode`: configura o modo de geração baseado na representação vetorial da voz.

A clonagem de voz somente deve ser habilitada mediante autorização explícita e documentada da pessoa correspondente.

## 6. Implantação do worker no RunPod

O worker remoto executa o modelo Qwen3-TTS e disponibiliza uma API HTTP para receber solicitações de geração.

### 6.1. Preparação do ambiente

Disponibilize o repositório no ambiente de GPU do RunPod e acesse sua pasta.

Instale as dependências específicas do worker:

```bash
python -m pip install --upgrade pip
pip install -r requirements-runpod.txt
```

### 6.2. Variáveis de ambiente do worker

Configure as variáveis no ambiente do RunPod:

| Variável | Descrição |
|---|---|
| `AUDIO_WORKER_TOKEN` | Token de autenticação com pelo menos 32 caracteres. |
| `TTS_MODEL_ID` | Modelo Qwen3-TTS utilizado. |
| `TTS_LANGUAGE` | Idioma de geração. |
| `AUDIO_WORKER_MAX_UPLOAD_BYTES` | Limite de upload, padrão de 10 MB. |
| `AUDIO_WORKER_MAX_RESPONSE_BYTES` | Limite de resposta, padrão de 50 MB. |
| `AUDIO_WORKER_MAX_TEXT_CHARS` | Limite de caracteres do texto de geração, padrão de 1200. |
| `PORT` | Porta disponibilizada pelo ambiente, padrão 8001. |

O valor de `AUDIO_WORKER_TOKEN` deve ser exatamente o mesmo configurado na aplicação local.

### 6.3. Inicialização

Execute:

```bash
chmod +x run_worker.sh
./run_worker.sh
```

O serviço será iniciado pelo Uvicorn, utilizando a porta definida em `PORT` ou, caso não exista, a porta `8001`.

O worker disponibiliza:

- `GET /health`: verificação de disponibilidade.
- `POST /v1/generate`: geração autenticada de áudio.

A plataforma deve disponibilizar a porta do serviço para comunicação HTTP. Em produção, utilize uma URL HTTPS.

Na primeira inicialização, o modelo poderá ser baixado do Hugging Face, conforme o cache disponível no ambiente.

## 7. Execução da aplicação

Com o worker disponível e a variável `AUDIO_WORKER_URL` configurada, inicie a aplicação local:

```bash
uvicorn app.api:app --host 127.0.0.1 --port 8001
```

Acesse:

`http://127.0.0.1:8001`

### Endpoints da aplicação

| Endpoint | Função |
|---|---|
| `/health` | Verificação de disponibilidade. |
| `/api/voices` | Listagem de vozes autorizadas. |
| `/api/presets` | Listagem dos presets contextuais. |
| `/api/generate` | Geração de áudio por texto. |
| `/api/generate-preset` | Geração utilizando um preset. |

A aplicação principal e o worker são serviços independentes. A aplicação local não precisa carregar o modelo de IA para realizar as gerações quando utiliza o worker remoto.

## 8. Segurança e privacidade

Os áudios de referência são dados pessoais e biométricos de voz. Devem permanecer em ambiente privado.

Medidas adotadas:

- Proteção de rotas por autenticação.
- Validação de autorização para clonagem de voz.
- Verificação dos arquivos de áudio enviados.
- Limites de tamanho de upload e resposta.
- Controle de tempo das requisições.
- Restrição de processos de inferência simultâneos.
- Limpeza dos arquivos temporários de geração.
- Proteção de arquivos sensíveis pelo `.gitignore`.

Os arquivos abaixo não devem ser publicados em repositórios públicos:

- `.env` e demais arquivos de credenciais.
- `engine/voices.json`.
- `engine/references/`.
- Áudios gerados em `engine/generated/`.

As chaves `API_SECRET_KEY` e `AUDIO_WORKER_TOKEN` são independentes e devem ser armazenadas com segurança.

Em produção, `APP_ENV=production` exige URL HTTPS para o worker e chaves com pelo menos 32 caracteres.

## 9. Observações

O catálogo foi copiado preservando os 16 presets e suas validações. A interface foi preservada sem alterações.

Este projeto é independente e não importa código do repositório principal da ZELIA.

As amostras já presentes no projeto foram mantidas para comparação.

A utilização de clonagem de voz deve respeitar a autorização explícita e documentada das pessoas correspondentes.
