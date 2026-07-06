# dp-agent-nfse-filler

Agente de análise, validação e correção automática de arquivos XML de **Nota Fiscal de Serviço Eletrônica (NFS-e)** brasileira, operado via LLM (Claude, Gemini, Cursor, GitCopilot, etc) Multi-CLI.

---

## O que faz

Recebe XMLs de NFS-e, detecta erros técnicos e de negócio, infere dados obrigatórios ausentes a partir do próprio contexto do XML, e aplica correções seguras e rastreáveis — sem inventar dados.

**Erros técnicos detectados:**
- Má formação XML (tags não fechadas, nesting incorreto)
- UTF-8 BOM indevido

**Erros de negócio detectados:**
- Campos obrigatórios ausentes ou vazios (prestador, tomador, serviço)
- Valores em formato inválido (CNPJ incompleto, CEP sem 8 dígitos, código IBGE errado)

**O sistema NÃO:**
- Inventa valores (CNPJ, endereço, códigos)
- Altera tags que já existem com dados
- Assume layout fixo — respeita a estrutura original de cada prefeitura
- Modifica valores numéricos (alíquotas, valores monetários)

---

## Estrutura de diretórios

```
dp-agent-nfse-filler/
├── _input-xmls/              ← XMLs originais a analisar (NUNCA modificados)
├── _output-xmls/             ← XMLs corrigidos gerados pelo sistema
├── _output-unknown-files/    ← XMLs não identificados como NFS-e (avaliação humana)
├── .claude/
│   ├── ORCHESTRATOR.md       ← Pipeline de 10 passos
│   ├── agents/               ← Especialista NFS-e
│   ├── rules/                ← Regras de correção e paths obrigatórios
│   ├── skills/               ← Classificador, Validador e Corretor XML
│   ├── hooks/                ← Pré-análise de encoding
│   ├── memories/             ← Memória de modelos já analisados
│   ├── harness/              ← Casos de teste end-to-end
│   └── scripts/              ← Scripts Python gerados para lote
├── AGENTS.md                 ← Documentação completa do sistema
└── CLAUDE.md                 ← Índice de configuração do Claude Code
```

**Regra de ouro:** `_input-xmls/` é somente leitura. O sistema grava o resultado em `_output-xmls/` com o mesmo nome de arquivo. Os originais permanecem intactos.

---

## Como usar

### Arquivo único

```
Analise este XML: _input-xmls/nome-do-arquivo.xml
```

### Todos os arquivos do diretório

```
Analise todos os XMLs em _input-xmls/
```

### XML colado diretamente na conversa

```
Analise este XML: <cole o XML aqui>
```

Neste caso o output é apresentado na conversa — nenhum arquivo é lido ou gravado.

---

## Pipeline de execução

```
[uma vez por sessão]
Passo 0 — Sincronização Git
     │
     ▼ [por arquivo]
Passo 1 — Classificação Obrigatória ⚠ SEMPRE (TagScorerEngine, 16 layouts)
     │ is_nfse: false ──▶ _output-unknown-files/ + aviso ao usuário
     │ is_nfse: true
     ▼
Passo 2 — Carregar memória de modelos conhecidos
     │
     ▼
Passo 3 — Pré-análise (encoding, estrutura mínima)
     │ H4 falhou?
     ├── sim ──▶ Passo 3.1 — Reconfirmação de Layout (reutiliza resultado Passo 1)
     │                 │ NFSe_CONFIRMADA/PROVAVEL → continua
     ▼◀────────────────┘
Passo 4 — Validação técnica + negócio
     │
     ▼
Passo 5 — Especialista NFS-e (campos ambíguos)
Passo 5.1 — Pesquisa web (links no XML + fontes públicas)
Passo 5.2 — Interação com usuário (campos irresolvíveis)
     │
     ▼
Passo 6 — Correção (único passo que modifica o XML)
     │
     ▼
Passo 7 — Gravação em _output-xmls/
     │
     ▼
Passo 8 — Relatório final
     │
     ▼
Passo 9 — Atualizar memória de modelos
     │
     ▼
Passo 10 — Commit e Push da Memória
```

---

## Modo lote

Quando `_input-xmls/` contém 2 ou mais arquivos do mesmo modelo, o sistema ativa automaticamente o **modo lote**:

1. **Fase 1 — Classificação Universal:** executa TagScorerEngine em TODOS os arquivos; move `NAO_NFSe` para `_output-unknown-files/`
2. **Fase 2 — Análise Amostral:** analisa o menor arquivo com o pipeline completo (Passos 1–9); resolve todos os campos irresolvíveis com o usuário
3. **Fase 3 — Geração de Script:** gera `.claude/scripts/fix_<modelo>.py` com as correções identificadas
4. **Fase 4 — Aprovação:** apresenta o plano ao usuário e aguarda confirmação explícita
5. **Fase 5 — Execução em Lote:** executa o script para processar todos os demais arquivos
6. **Fase 6 — Relatório Consolidado:** gera relatório com resultado de cada arquivo

```bash
python .claude/scripts/fix_<modelo>.py \
  --input _input-xmls/ \
  --output _output-xmls/ \
  --report _output-xmls/relatorio-lote.json \
  --skip-existing
```

Os scripts usam apenas stdlib Python (sem dependências externas).

---

## Saída

Cada XML processado gera:

- **Arquivo corrigido** em `_output-xmls/` com anotações inline de proveniência:
  ```xml
  <cnpj>20281373000195</cnpj><!-- CORRIGIDO: valor obtido de prestador/dados_empresa/cnpj -->
  ```

- **Relatório JSON** com:
  ```json
  {
    "correcoes_aplicadas": [...],
    "revisar": [...],
    "irresolutos": [...]
  }
  ```

| Status | Significado |
|---|---|
| `correcoes_aplicadas` | Campos inseridos com confiança alta ou média |
| `revisar` | Correções aplicadas com confiança média — requerem validação humana |
| `irresolutos` | Campos obrigatórios que não puderam ser inferidos — requerem intervenção humana |

---

## Campos obrigatórios verificados

| Seção | Campos |
|---|---|
| Nota | `numero`, `data_emissao` |
| Prestador | `razao_social`, `cpfcnpj`, `inscricao_municipal`, `logradouro`, `codigo_cidade`, `uf`, `cep` |
| Tomador | `razao_social`, `cpfcnpj` (ou `id_estrangeiro`), `logradouro`, `codigo_cidade`, `uf`, `cep` |
| Serviço | `valor`, `cnae`, `item_lista_servico`, `codigo_tributacao_municipio` |

O sistema reconhece aliases de tags usados por diferentes prefeituras (ex: `cnpj`, `CNPJ`, `documento`, `nrDocumento` são todos reconhecidos como `cpfcnpj`).

---

## Requisitos

- [Claude Code](https://claude.ai/code) com acesso ao projeto
- [Gemini Cli](https://google-gemini.github.io/gemini-cli/) com acesso ao projeto
- Python 3.x (apenas para execução dos scripts de lote — stdlib apenas, sem pip)
