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
├── _input-xmls/          ← XMLs originais a analisar (NUNCA modificados)
├── _output-xmls/         ← XMLs corrigidos gerados pelo sistema
├── .claude/
│   ├── ORCHESTRATOR.md   ← Pipeline de 7 passos
│   ├── agents/           ← Especialista NFS-e
│   ├── rules/            ← Regras de correção e paths obrigatórios
│   ├── skills/           ← Validador e Corretor XML
│   ├── hooks/            ← Pré-análise de encoding
│   ├── memories/         ← Memória de modelos já analisados
│   ├── harness/          ← Casos de teste end-to-end
│   └── scripts/          ← Scripts Python gerados para lote
├── AGENTS.md             ← Documentação completa do sistema
└── CLAUDE.md             ← Índice de configuração do Claude Code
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
XML de entrada
     │
     ▼
Passo 0 — Carregar memória de modelos conhecidos
     │
     ▼
Passo 1 — Pré-análise (encoding, estrutura mínima)
     │
     ▼
Passo 2 — Validação técnica + negócio
     │
     ▼
Passo 3 — Especialista NFS-e (campos ambíguos)
Passo 3b — Pesquisa web (links no XML + fontes públicas)
Passo 3c — Interação com usuário (campos irresolvíveis)
     │
     ▼
Passo 4 — Correção (único passo que modifica o XML)
     │
     ▼
Passo 5 — Gravação em _output-xmls/
     │
     ▼
Passo 6 — Relatório final
     │
     ▼
Passo 7 — Atualizar memória de modelos
```

---

## Modo lote

Quando `_input-xmls/` contém 2 ou mais arquivos do mesmo modelo, o sistema ativa automaticamente o **modo lote**:

1. Analisa o menor arquivo com o pipeline completo (resolve todos os campos irresolvíveis com o usuário)
2. Gera um script Python em `.claude/scripts/fix_<modelo>.py` com as correções identificadas
3. Apresenta o plano ao usuário e aguarda confirmação
4. Executa o script para processar todos os demais arquivos
5. Gera relatório consolidado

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
- [Gemini](https://google-gemini.github.io/gemini-cli/) com acesso ao projeto
- Python 3.x (apenas para execução dos scripts de lote — stdlib apenas, sem pip)
