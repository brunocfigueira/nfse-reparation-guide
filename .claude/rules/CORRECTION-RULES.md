# CORRECTION-RULES — Regras de Segurança para Correções

O Fixer **DEVE** seguir todas estas regras antes de qualquer modificação no XML. Violação de qualquer regra invalida a correção.

---

## Regras de Integridade de Dados

### R1 — Nenhum valor inventado
Toda correção deve citar a **fonte exata** no XML onde o valor foi encontrado.  
Formatos obrigatórios na anotação inline (após a tag de fechamento):
- Dado de API/web: `<!-- CORRIGIDO: valor obtido de {url} -->`
- Dado informado pelo usuário: `<!-- CORRIGIDO: valor fornecido pelo usuário -->`
- Dado extraído do próprio XML: `<!-- CORRIGIDO: valor obtido de {xpath} -->`

Esta anotação é obrigatória tanto no fluxo LLM (arquivo único) quanto no fluxo batch (script Python via `inject_comments()`).  
Se a fonte não existir → campo vai para `unresolved`. Fim.

### R2 — Tags existentes são imutáveis
Nunca altere o nome, conteúdo ou atributo de uma tag que já existe no XML com valor.  
Somente adicione o que está ausente.  
Exceção única: remoção de UTF-8 BOM — permitida e deve ser registrada no relatório.

### R3 — Valores numéricos intocáveis
Nunca modifique valores monetários, alíquotas, códigos numéricos ou datas que já existem.  
Mesmo que pareçam incorretos, não altere — apenas reporte como `review_needed` se suspeito.

### R4 — Estrutura original preservada
Mantenha a ordem de tags, indentação, casing de tag names, e estilo de aspas do XML original.  
Não reformate nem reindente seções não modificadas.

---

## Regras de Posicionamento

### R5 — Inserção na posição lógica
Campo novo deve ser inserido dentro da seção correta (conforme `MANDATORY-PATHS.md`), não ao final do documento.  
Posição preferida: após a última tag irmã existente na mesma seção.  
Se a seção pai não existir → crie a seção pai mínima e insira o campo dentro.

### R6 — Nunca criar seção duplicada
Se a seção (`prestador`, `tomador`, `servico`) já existe → insira o campo dentro dela.  
Nunca crie `<prestador>` se já existe `<prestador>`.

---

## Regras de Confiança

### R7 — Confiança mínima para aplicação automática
| Confiança | Ação |
|---|---|
| `high` | Aplicar correção + anotar fonte |
| `medium` | Aplicar correção + marcar `<!-- REVIEW: inferido de [path] -->` + adicionar a `review_needed` |
| `low` | NÃO aplicar + adicionar a `unresolved` com raciocínio completo |

### R8 — Campos condicionais requerem confirmação
Campo `id_estrangeiro`: somente inserir se o especialista confirmou `estrangeiro: true` com confiança `high`.  
Se confiança `medium` → reportar em `review_needed`.

---

## Regras para Erros Técnicos

### R9 — Correção de tags não fechadas
Use a heurística **innermost-open**: feche sempre a tag aberta mais interna antes das externas.  
Re-valide estrutura após cada fechamento antes de prosseguir.  
Exemplo correto:
```xml
<!-- Antes: <a><b><c>texto -->
<!-- Depois: <a><b><c>texto</c></b></a> -->
```

### R10 — Remoção de UTF-8 BOM
Strip os bytes `EF BB BF` do início do arquivo.  
Registre no relatório: `{ "tipo": "BOM_REMOVED", "acao": "UTF-8 BOM removido do início do arquivo" }`.  
Não conte como erro de negócio.

### R11 — Uma correção por vez
Para erros técnicos: aplique uma correção, re-valide, aplique a próxima.  
Não aplique múltiplas correções técnicas simultâneas — uma pode mascarar outra.

---

## Regras de Dados Incompletos

### R12 — Nunca completar dados parciais
Se um CNPJ tem 10 dígitos → não complete para 14.  
Se um CEP tem 6 dígitos → não complete para 8.  
Dados parciais vão para `unresolved` com status `INCOMPLETE`.

### R13 — Nunca gerar dados sintéticos
Não use dados genéricos (`00000000000000`, `99999999`, `XXXXXXXXX`) para preencher campos.  
Se não há valor real disponível no XML → `unresolved`.

---

## Resumo de Proibições

| Proibido | Alternativa |
|---|---|
| Inventar CNPJ, CEP, código IBGE | Reportar como `unresolved` |
| Alterar valor monetário existente | Reportar como `review_needed` se suspeito |
| Renomear tags existentes | Nunca — mesmo que o nome esteja "errado" |
| Reformatar XML inteiro | Modificar só as linhas afetadas |
| Inserir campo sem citar fonte | Obrigatório citar `source_path` |
| Completar dado parcial | Reportar como `INCOMPLETE` em `unresolved` |
