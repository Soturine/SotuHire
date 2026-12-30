# Evolução integral — ledger 2026-12

Registro vivo do trabalho iniciado em 2026-12-29 sobre `main` `4ec99e3` (v2.1.0). Estados: `VERIFIED`
(reproduzido e corrigido), `REFUTED`, `PARTIAL`, `BLOCKED`. Cada linha aponta o teste ou o commit.

## Dependências

| Item | Estado | Evidência |
| --- | --- | --- |
| SH-DEC-01 / #63, zod 3 | `VERIFIED` | nenhum arquivo alcançável importava `zod`, `@hookform/resolvers` ou `date-fns`; removidos em vez de migrados. `npm audit` de 11 (1 crítica, 2 altas) para 0, sem `--force` |
| #62, lock Python | `VERIFIED` | `uv.lock` com hashes é o que o CI instala; `pip-audit` lê o lock com os extras `dev`, `ai` e `docs` |
| #69, Ruff 0.17.5 | integrado | pin e pre-commit juntos |
| #70, pypdf 7 | integrado | limites novos de imagem, XFA e object streams; suíte inteira passa |
| #72, globals 17 | integrado | ESLint sem erro |
| #75, Actions | integrado | os quatro SHAs conferidos contra as tags oficiais |
| #71, google-genai 3 | `BLOCKED` | a major troca o cliente HTTP e a API padrão de `v1beta` para `v1`, sem os aliases `-latest`. Precisa de uma chamada real, e não há chave autorizada para teste |

### Exceção: Pillow, GHSA-rr9w-vmjp-9cg9

Moderada, publicada em 2026-12-22, atinge todas as versões e não tem correção lançada. Exige
`ImageMath` com divisão ou módulo sobre um TIFF hostil. O Pillow entra pelo reportlab, que o SotuHire
usa só para texto. A API e os módulos não importam `PIL`; quatro scripts de captura de mídia importam
`PIL.Image` para tratar PNGs gerados por eles mesmos, e nenhum usa `ImageMath`. Um teste falha se isso
mudar. Rever quando sair uma versão posterior à 13.0.0.
