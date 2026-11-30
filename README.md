# ZELIA Audio Studio

Aplicação local independente para testar mensagens, presets e vozes do módulo de áudio da ZELIA.

## Estrutura
- `app/`: API FastAPI e catálogo dos 16 presets.
- `engine/`: serviço Qwen TTS, gerenciador de vozes, metadados e áudios de referência.
- `web/`: interface web do Audio Studio.
- `engine/generated/`: amostras já existentes; novas gerações são removidas após o envio ao navegador.

## Requisitos
Python 3.12 recomendado. macOS em Apple Silicon é recomendado para execução com MPS. Na primeira geração, o Qwen pode baixar o modelo `Qwen/Qwen3-TTS-12Hz-1.7B-Base`, caso ele ainda não esteja no cache local.

## Instalação (macOS)
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Executar
```bash
uvicorn app.api:app --host 127.0.0.1 --port 8001
```
Abra http://127.0.0.1:8001. A API também oferece `/health`, `/api/voices`, `/api/presets`, `/api/generate` e `/api/generate-preset`. O modelo só é carregado na primeira geração. MPS é usado quando disponível; caso contrário, o serviço usa CPU.

## Privacidade e autorização
Os áudios de referência são dados pessoais de voz. Mantenha esta pasta em ambiente privado e não publique os arquivos nem os metadados de voz em repositórios públicos. Use clonagem de voz somente com autorização explícita e válida das pessoas retratadas.

## Observações
O catálogo foi copiado preservando os 16 presets e sua validação. A interface foi preservada sem alterações. Este projeto não importa código do repositório principal ZELIA. As amostras já presentes no ZIP foram mantidas para comparação.
