# content-amostra (estrutura de exemplo)

> **Conteudo real removido por direitos autorais.**
> Os arquivos desta pasta sao apenas placeholders que mostram o **formato esperado** pela ingestao.
> Pra rodar o sistema com conteudo real, capture pelo LMS (passo 3 do [`COMO-RODAR-LOCAL.md`](../COMO-RODAR-LOCAL.md)).

## Formato esperado

```
content-amostra/
├── aulas/
│   ├── exemplo-aula.md          <- transcricao / texto da aula em Markdown
│   └── exemplo-aula.meta.json   <- metadados (modulo, aula, titulo, duracao, etc.)
├── codigo/
│   └── exemplo-projeto/         <- snippets / projetos de referencia do curso
│       └── README.md
├── leituras/
│   └── indicacoes.md            <- lista de leituras complementares
└── referencias/
    └── referencias.json         <- links externos estruturados
```

## Como o avaliador roda

1. Capture o conteudo real do LMS (voce precisa ter acesso ao curso).
2. Organize na mesma estrutura acima dentro de `content/disciplinas/<id-disciplina>/`.
3. Rode `python ingestion/run.py`.

A ingestao percorre `aulas/`, `codigo/`, `leituras/` e `referencias/` automaticamente — basta respeitar os nomes das pastas e o esquema dos `.meta.json` mostrado nos exemplos.
