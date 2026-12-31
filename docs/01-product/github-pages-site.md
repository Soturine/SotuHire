# Site público e aplicativo

O [site público](https://soturine.github.io/SotuHire/) apresenta o SotuHire e guarda a documentação.
Ele é estático: não lê currículos, não chama IA e não conversa com o aplicativo no seu computador. O
exemplo da página inicial usa uma vaga fictícia e nada é gravado.

O aplicativo roda no seu computador com `python start.py`.

## A demonstração

A [demonstração](https://soturine.github.io/SotuHire/demo/dashboard/) são as mesmas telas do aplicativo, com
pessoas e vagas fictícias. Não há servidor por trás, então:

- a análise de uma vaga ou de um currículo mostra um resultado de exemplo, não o do seu texto;
- as mudanças valem enquanto a página está aberta e podem voltar ao início ao recarregar;
- a página recusa qualquer conexão, até com um SotuHire aberto no mesmo computador. Nada é enviado.

## Como o site é feito

| Parte | Onde |
| --- | --- |
| Páginas iniciais em português e inglês | `docs/index.md`, `docs/en/` |
| Tema, idioma por página e estilos | `overrides/`, `docs/stylesheets/` |
| Demonstração | `npm run build:online` em `apps/web`; `npm run test:online` abre cada tela |
| Guia da extensão | gerado de `browser-extension/README.md` por `docs/hooks/extension_guide.py` |
| Imagens e vídeos | `scripts/capture_readme_media.py`, `scripts/capture_extension_screenshots.py` |
| Publicação | `.github/workflows/docs.yml`, a cada mudança em `main` |

Fontes e scripts saem do próprio site. A documentação técnica é escrita em português; em inglês há a
apresentação, os primeiros passos e a extensão.

```bash
pip install -e ".[docs]"
mkdocs serve
mkdocs build --strict
```
