# Testes de screenshots

As imagens da documentação mostram o app real com dados fictícios. Nenhuma pode mostrar chave de IA,
token, currículo ou endereço de uma pessoa de verdade.

| O que | Script | Dados |
| --- | --- | --- |
| App web, GIF e vídeo do README | `python scripts/capture_readme_media.py` | os de exemplo do próprio app |
| Extensão | `python scripts/capture_extension_screenshots.py` | páginas e respostas de teste |
| Site da documentação | `python scripts/capture_docs_screenshots.py` | só páginas públicas |

As imagens `sotuhire-v*.png` são o registro histórico de versões anteriores e não são refeitas. O
script que capturava a interface antiga em Streamlit foi removido em 2026-12: ele preparava a cena
gravando na pasta `data/` de quem o rodasse e devolvia o conteúdo depois, e uma interrupção no meio
deixaria dados de exemplo no lugar dos dados da pessoa. Ele continua no histórico do Git.

## Screenshots atuais da extensão

`scripts/capture_extension_screenshots.py` usa somente dados fictícios e stubs locais. O conjunto
atual cobre popup, Companion conectada/offline, vaga, edital, GitHub, lote, fila offline,
configuração Gemini/OpenAI sem chave, contexto seguro, diagnóstico de compatibilidade e modal de
análise. O script não consulta provider externo nem inclui storage real do navegador.

## Site da documentação

```bash
mkdocs serve
python scripts/capture_docs_screenshots.py --base-url http://127.0.0.1:8000/SotuHire/ --gif
```
