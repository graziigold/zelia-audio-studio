# ZELIA Audio Studio

Backend de geração de áudio contextual integrado à aplicação principal da ZELIA.

## Arquitetura de produção

- Interface: exclusivamente na aplicação principal da ZELIA. O diretório web/ não é publicado pelo container Serverless.
- API: FastAPI exposta pelo Runpod Serverless Load Balancer.
- Inferência: Qwen3-TTS carregado sob demanda no mesmo processo. Não existe chamada HTTP para um segundo worker.
- Persistência: Network Volume do Runpod para cache Hugging Face, catálogo de vozes e áudios de referência.
- WAVs gerados: arquivos temporários em /tmp/zelia-audio/generated, removidos após a resposta HTTP.

O gateway Load Balancer do RunPod exige Authorization: Bearer <RUNPOD_API_KEY>. A aplicação principal também envia X-Audio-Studio-Key, que deve corresponder ao API_SECRET_KEY deste serviço. O segredo RunPod fica somente na aplicação principal; não configure RUNPOD_API_KEY no container.

## Endpoints

| Método | Rota | Uso |
|---|---|---|
| GET | /ping | Health check exigido pelo RunPod Load Balancer (sem autenticação) |
| GET | /health | Health check alternativo sem autenticação |
| GET | /api/voices | Vozes autorizadas |
| GET | /api/presets | Catálogo dos 16 presets |
| POST | /api/generate-preset | Geração por preset |
| POST | /api/generate | Geração por texto |
| POST | /api/location-context | Contexto geográfico |

Todas as rotas /api/* exigem autenticação em produção. Após o gateway RunPod validar o Bearer token, a aplicação principal envia X-Audio-Studio-Key para autenticação interna. O serviço também aceita Bearer token diretamente para desenvolvimento e testes. Apenas chamadas locais de loopback em ambiente development/testing dispensam autenticação.

## Configuração do template RunPod Serverless Load Balancer

A imagem usa a porta HTTP **8002**. O template do endpoint deve expor exatamente `8002/http` e definir:

- `PORT=8002`
- `PORT_HEALTH=8002`
- `HEALTH_CHECK_PATH=/ping`

O health check deve usar HTTP na porta 8002 e caminho `/ping`. A aplicação escuta em `0.0.0.0:8002`; o endpoint só deve receber tráfego quando `GET /ping` retornar HTTP 200. Não use a porta 80 com esta imagem sem alterar conjuntamente as variáveis e a porta exposta no Dockerfile.

Monte o Network Volume em `/runpod-volume`. Mantenha o endpoint com workers mínimos em zero enquanto não estiver em uso para evitar custo de GPU.

## Imagem Serverless

Dockerfile.serverless instala dependências da API e do Qwen e copia app/, engine/ e workers/. A interface web independente não é copiada nem servida.

## Variáveis de ambiente

| Variável | Descrição |
|---|---|
| APP_ENV | Use production no Runpod. |
| API_SECRET_KEY | Segredo Bearer compartilhado com a aplicação principal; mínimo 32 caracteres. |
| ZELIA_DATA_DIR | Diretório de dados no volume; padrão /runpod-volume/zelia-audio. |
| ZELIA_GENERATED_DIR | Diretório temporário dos WAVs; padrão /tmp/zelia-audio/generated. |
| HF_HOME | Cache Hugging Face no volume persistente. |
| TTS_MODEL_ID | Modelo Qwen3-TTS. |
| TTS_LANGUAGE | Idioma, padrão Portuguese. |
| GEOAPIFY_API_KEY | Chave para contexto geográfico. |

## Catálogo e referências de voz

O serviço procura o catálogo nesta ordem:

1. $ZELIA_DATA_DIR/voices.json (recomendado no Network Volume).
2. engine/voices.json (se fornecido no repositório privado).
3. engine/voices.example.json (somente exemplos não autorizados).

Os caminhos reference_audio do catálogo são relativos a ZELIA_DATA_DIR e devem apontar para arquivos dentro de references/. Exemplo de estrutura:

/runpod-volume/zelia-audio/
  voices.json
  references/
    bruna/reference.wav
    renan/reference.wav
    jeff/reference.wav
    alexandre/reference.wav

Mantenha authorized_for_voice_cloning=true somente quando houver autorização explícita e documentada. Áudios de referência são dados biométricos: mantenha-os em armazenamento privado, com acesso restrito. Não os versione no Git, mesmo em repositório privado.

## Desenvolvimento local

Instale as dependências:

pip install -r requirements.txt -r requirements-runpod.txt

Configure API_SECRET_KEY, ZELIA_DATA_DIR e uma GPU CUDA compatível para inferência. Inicie com:

uvicorn app.api:app --host 0.0.0.0 --port 8002

O modelo é carregado sob demanda na primeira geração. O health check não carrega a GPU nem o modelo.
