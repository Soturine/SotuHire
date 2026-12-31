# Documento canônico, ingestão e exports

O Resume Studio mantém um `CanonicalProfessionalDocument` como fronteira de conteúdo. Editor,
preview textual, snapshots, JSON Resume, DOCX e PDF recebem a mesma estrutura habilitada; cada
representação expõe um SHA-256 verificável. Currículo Mestre e variante permanecem documentos
distintos: o snapshot informa `document_kind`, `master_resume_id` e `resume_variant_id` sem usar o
ID do mestre como se fosse uma variante.

## Ingestão local

O endpoint autenticado `POST /api/v1/resume-studio/ingest` aceita conteúdo base64 de PDF, DOCX,
HTML, TXT e JSON Resume. O pipeline:

- limita o arquivo a 10 MiB, o texto a 2 milhões de caracteres e PDF a 200 páginas;
- valida assinatura PDF/DOCX e rejeita extensão incompatível, caminhos e binários desconhecidos;
- rejeita PDF criptografado e contêiner DOCX com volume ou razão de compressão inseguros;
- nunca acessa rede e apenas avisa/ignora relacionamentos externos do DOCX;
- remove script, iframe, objeto, embed, estilos e handlers ativos do HTML;
- valida JSON Resume semanticamente, preservando o objeto estruturado;
- registra hash, método e localização por página em SQLite;
- classifica cada fato importado como `sourced`, nunca `confirmed`.

Página de PDF que é só imagem é declarada (`page_is_image`), nunca tratada como vazia. Com o extra
opcional `ocr` (`python start.py --ocr`, cerca de 300 MB), as letras são reconhecidas neste
computador, em um processo separado que não consegue abrir conexões. O resultado vem marcado
(`page_read_by_ocr`), o documento fica em `needs_review` e nada é confirmado sozinho. Limites: 10
páginas e 60 segundos por arquivo. DOCX com imagem no lugar do texto não passa por OCR.

Quando a imagem é ruim, linhas ficam sem ler ou poucas palavras são achadas, e a página também recebe
`page_read_in_part`, com gravidade `problem`. Se só algumas linhas não forem notadas pelo OCR e o resto
sair nítido, não há como saber: por isso a comparação com o arquivo continua necessária. Fonte de PDF
que não diz qual é cada letra gera `replaced_characters`.

## Exports

DOCX é gerado por `python-docx` com headings e parágrafos sem tabelas de layout. PDF é gerado por
ReportLab, em A4 ou Letter, sem LibreOffice, navegador, rede ou dependência de sistema operacional.
O endpoint devolve o binário em base64 com MIME, tamanho, page size e hash canônico; JSON Resume
permanece objeto JSON interoperável e inclui metadados de evidência SotuHire.
