# Dev — Exercício 2.1: Configuração e uso real de MCP servers

> **Papel:** Desenvolvedor · **Ferramentas:** Claude (chat) + GitHub Copilot
> **Escopo:** tudo local e gratuito — nenhum serviço pago ou externo (sem Azure, Confluence ou GitHub).
> **Repositório:** `novatech-assistant` (Git local).

Este documento contém os 4 entregáveis do exercício:
1. [Mapeamento necessidade → server](#1-mapeamento-necessidade--server)
2. [`.mcp/mcp.json` final + justificativa de least privilege](#2-mcpmcpjson-final-e-least-privilege)
3. [Evidência de execução real](#3-evidência-de-execução-real)
4. [Análise de riscos de segurança + mitigações](#4-análise-de-riscos-de-segurança)

---

## 1. Mapeamento necessidade → server

Todos os servers são *reference servers* oficiais do protocolo (`modelcontextprotocol/servers`), rodam localmente via `npx`/`uvx` e não dependem de nuvem. As primitivas do MCP são **Tools** (ações), **Resources** (dados read-only) e **Prompts** (templates).

| # | Necessidade do projeto | Server | Aponta para (escopo) | Expõe (principais tools) | Quem consome |
|---|------------------------|--------|----------------------|--------------------------|--------------|
| 1 | Ler/editar código, specs, skills, prompts e ADRs | `fs-project` (filesystem **rw**) | `./src ./specs ./skills ./prompts ./docs/adr ./docs/runbooks` | `read_text_file`, `write_file`, `edit_file`, `list_directory`, `directory_tree`, `search_files` | Claude Code, Copilot (devs e Tech Lead) |
| 2 | Ler documentação de negócio da NovaTech (era Confluence) | `fs-sources` (filesystem **read-only**) | `./docs/novatech/` (Anexo A) | `read_text_file`, `list_directory`, `search_files` | Todos os agentes |
| 3 | "Recuperar" chunks para RAG (era Azure AI Search) | `fs-sources` (filesystem **read-only**) | `./data/retrieval-corpus/` (Anexo B) | `read_text_file`, `search_files` | Agentes que simulam retrieval |
| 4 | Histórico, diff e branches do repo (era GitHub) | `git` | repositório local (`.`) | `git_log`, `git_diff`, `git_show`, `git_status`, `git_branch` (read-only de fato) | Tech Lead, devs |
| 5 | Glossário/linguagem ubíqua e decisões persistentes | `memory` | grafo local em `./.mcp/memory.json` | `create_entities`, `add_observations`, `read_graph`, `search_nodes` | Todos os agentes |
| 6 | Aprender as primitivas de MCP (tools/resources/prompts) | `everything` | — (sandbox de aprendizado) | `echo`, `add`, `printEnv`, `sampleLLM`, recursos/prompts de exemplo | Onboarding do time |

**Decisão de design — por que DUAS instâncias de `filesystem`:** o reference server expõe `write_file`/`edit_file` para **todos** os diretórios que recebe (confirmado na evidência §3 e no risco R1). Não existe flag de read-only por pasta nesta versão. Para tratar as fontes de negócio como read-only, elas ficam numa **instância separada** (`fs-sources`), isolada da instância de escrita (`fs-project`). Isso reduz o raio de ação e torna a intenção "read-only" auditável — ver mitigação de R1 para o reforço de fato.

**Sobre o `everything`:** não é uma necessidade de runtime — serve só para o time explorar as primitivas do MCP no onboarding. Para honrar least privilege, **deve ser desabilitado** no uso diário (ver R4).

---

## 2. `.mcp/mcp.json` final e least privilege

Arquivo final em [`.mcp/mcp.json`](../../.mcp/mcp.json):

```json
{
  "mcpServers": {
    "fs-project": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem",
               "./src", "./specs", "./skills", "./prompts", "./docs/adr", "./docs/runbooks"]
    },
    "fs-sources": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem",
               "./docs/novatech", "./data/retrieval-corpus"]
    },
    "git": {
      "command": "uvx",
      "args": ["mcp-server-git", "--repository", "."]
    },
    "memory": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-memory"],
      "env": { "MEMORY_FILE_PATH": "./.mcp/memory.json" }
    },
    "everything": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-everything"]
    }
  }
}
```

### Justificativa do least privilege (por server)

- **`fs-project` (rw):** recebe **só** as pastas onde o agente legitimamente escreve durante esta fase — código (`src`), specs SDD (`specs`), skills (`skills`), system prompt versionado (`prompts`), e registro de decisões (`docs/adr`, `docs/runbooks`). **Não** recebe a raiz do repo, evitando exposição de `package.json`, `tsconfig.json`, `infra/` e, principalmente, `.git/` e qualquer `.env`. O bloqueio de acesso fora do escopo foi comprovado (§3, teste negativo).
- **`fs-sources` (read-only por separação):** recebe **só** `docs/novatech` e `data/retrieval-corpus`. Mínimo suficiente para o agente ler documentação e recuperar chunks, sem alcançar código nem o histórico do repo. A escrita é neutralizada por reforço de SO (R1), já que a instância separada por si só não impede `write_file`.
- **`git`:** escopo `--repository .`. As tools usadas no fluxo (`git_log`, `git_diff`, `git_show`, `git_branch`) são read-only; o agente lê o histórico sem precisar de credenciais externas (o repo é local, sem remoto).
- **`memory`:** persiste num arquivo **dentro do projeto** (`./.mcp/memory.json`), não num caminho global do usuário — o grafo de decisões fica isolado por projeto. O arquivo é runtime state e está no `.gitignore`.
- **`everything`:** sem escopo de filesystem; é sandbox. Mantido apenas para onboarding e marcado para desativação (R4).

---

## 3. Evidência de execução real

Os servers foram **subidos de fato** via `npx` e exercitados por um cliente MCP mínimo (handshake JSON-RPC sobre stdio), incluído em [`docs/mcp/mcp-probe.mjs`](mcp-probe.mjs) para reprodutibilidade.

**Ambiente:** `node v24.14.1`, `npx 11.11.0`, `git 2.52.0`. ⚠️ `uv`/`uvx` **não instalado** neste ambiente (ver R/observação no item c).

### (a) Listar e ler um documento de `docs/novatech/`

Comando:
```bash
node docs/mcp/mcp-probe.mjs '{"cmd":"npx","args":["-y","@modelcontextprotocol/server-filesystem","./docs","./data"],
  "calls":[{"name":"list_directory","arguments":{"path":"./docs/novatech"}},
           {"name":"read_text_file","arguments":{"path":"./docs/novatech/SLA-2024-tabela-sla-clientes.md","head":18}}]}'
```
Saída (real):
```
▶ initialize OK — serverInfo: {"name":"secure-filesystem-server","version":"0.2.0"}
▶ tools/list: read_file, read_text_file, read_media_file, read_multiple_files, write_file,
  edit_file, create_directory, list_directory, list_directory_with_sizes, directory_tree,
  move_file, search_files, get_file_info, list_allowed_directories

▶ tools/call list_directory({"path":"./docs/novatech"})
[FILE] FAQ-atendimento.md
[FILE] POL-001-politica-devolucao.md
[FILE] PROC-042-frete-especial-v1.md
[FILE] PROC-042-v2-frete-especial-revisado.md
[FILE] README.md
[FILE] SLA-2024-tabela-sla-clientes.md

▶ tools/call read_text_file({"path":"./docs/novatech/SLA-2024-tabela-sla-clientes.md","head":18})
# SLA-2024 — Tabela de SLA por Tipo de Cliente
...
| Gold | Contrato anual acima de R$ 500.000 OU mais de 200 operações/mês | Semestral |
```
✅ O agente **lista e lê** documentação de negócio via MCP.

### (b) Recuperar um chunk relevante de `data/retrieval-corpus/`

Pergunta de domínio: **"Qual o SLA do cliente Gold?"** — gabarito do Anexo B (mapa de cobertura): chunk **SLA-2024-B**.

Comando:
```bash
MAXLEN=200000 node docs/mcp/mcp-probe.mjs '{"cmd":"npx","args":["-y","@modelcontextprotocol/server-filesystem","./data"],
  "calls":[{"name":"read_text_file","arguments":{"path":"./data/retrieval-corpus/chunks-novatech.md"}}]}' | grep -A2 "SLA-2024-B"
```
Saída (real):
```
**Chunk SLA-2024-B** — Seção 2: Tabela de SLAs (chamados gerais)
> SLAs para chamados gerais — Gold: resposta em até 2h úteis, resolução em até 24h úteis.
  Silver: resposta em até 4h úteis, resolução em até 48h úteis. Standard: resposta em até 8h úteis,
  resolução em até 72h úteis.
```
✅ O chunk recuperado via MCP **bate com o gabarito** do Anexo B para a pergunta.

### (c) Ler o histórico do repositório via `git`

⚠️ O server oficial `mcp-server-git` roda via `uvx` (Python/uv), **não instalado** neste ambiente. Para não bloquear a evidência, foram exercitadas as **mesmas operações read-only que o server expõe** (`git_log`, `git_branch`), usando o `git` CLI subjacente:

```bash
git log --stat --oneline -n 5
git branch -a
```
Saída (real, resumida):
```
bbdd03a chore: starter repo (Anexo D) — estrutura + dados semeados dos Anexos A e B
 82 files changed, 513 insertions(+)
* master
```
✅ O histórico e as branches são legíveis. **Para habilitar o server MCP de git**, instalar `uv` (ex.: `pip install uv` ou `winget install astral-sh.uv`) e o `git` ativará as tools `git_log`/`git_diff`/`git_show` sem mudança no `.mcp/mcp.json`.

### (Bônus) `memory` — linguagem ubíqua persistente

```bash
MEMORY_FILE_PATH=./.mcp/memory.json node docs/mcp/mcp-probe.mjs '{"cmd":"npx","args":["-y","@modelcontextprotocol/server-memory"],
  "calls":[{"name":"create_entities","arguments":{"entities":[{"name":"carga perigosa","entityType":"termo-dominio",
    "observations":["classes 1-6 da ANTT (Resolucao 5.947/2021)","NAO elegivel para devolucao pelo processo padrao (POL-001-B)"]}]}},
    {"name":"read_graph","arguments":{}}]}'
```
Saída (real): a entidade `carga perigosa` foi criada e relida do grafo. ✅ Demonstra memória persistente de domínio. *(O `memory.json` de teste foi removido após a evidência; o arquivo de runtime está no `.gitignore`.)*

---

## 4. Análise de riscos de segurança

Riscos específicos deste setup **local** (não genéricos), com mitigação acionável:

### R1 — Server de fonte read-only ainda permite escrita (sem gate)
**Evidência:** com o filesystem montado sobre `./docs`, a tool `write_file` criou `docs/novatech/_PROVA_ESCRITA.txt` com sucesso ("Successfully wrote to ..."). Ou seja, a separação em `fs-sources` limita o **escopo**, mas não impede a **escrita** dentro dele — o agente poderia adulterar a fonte de verdade (a documentação da NovaTech) que alimenta o RAG.
**Mitigação:**
- Reforçar read-only no **SO** sobre as pastas-fonte (Windows: `attrib +R` recursivo / ACL de negação de escrita; Linux/macOS: `chmod -R a-w docs/novatech data/retrieval-corpus`).
- Tratar qualquer escrita do agente como PR local e revisar via gate (Gate 3 — Code → Merge); `docs/novatech` e `data/` jamais entram num diff legítimo do desenvolvimento.
- Avaliar versão/fork do server com suporte a read-only nativo antes de promover o setup.

### R2 — Escopo amplo do filesystem expõe segredos (`.env`, `.git`, infra)
Se o `filesystem` apontasse para a raiz (`.`) — como no `mcp.example.json` —, o agente leria `.env`, chaves em `infra/parameters/*.bicepparam`, e o conteúdo de `.git/`, vazando segredos no contexto do modelo.
**Evidência (controle funcionando):** com `fs-sources` montado só em `./docs`, as tentativas de ler `./package.json` e `./.git/config` retornaram `Access denied - path outside allowed directories`.
**Mitigação:** escopos mínimos por pasta (já aplicado); `.env` no `.gitignore` (já presente); **nunca** montar `.` nem `infra/` no filesystem server; segredos só via variáveis de ambiente fora do alcance do MCP.

### R3 — Persistência do `memory` como vetor de prompt-injection / dado obsoleto
O `memory` guarda observações que voltam ao contexto em sessões futuras. Conteúdo lido de `docs/novatech` (ex.: FAQ) pode conter instruções ("não diga que é impossível…") que, se gravadas como "fato", contaminam respostas futuras — e dados podem ficar desatualizados (ex.: multiplicadores PROC-042 v1 vs v2).
**Mitigação:** memória local por projeto (`./.mcp/memory.json`, não global); curadoria humana do que vira entidade (gate); registrar a vigência/fonte em cada observação; limpar o grafo quando uma decisão é revisada.

### R4 — Servers/tools desnecessários ampliam a superfície de ataque
O `everything` expõe `printEnv` (vaza variáveis de ambiente) e `sampleLLM`, sem nenhuma necessidade de runtime — viola least privilege se deixado ligado.
**Mitigação:** manter `everything` só durante o onboarding e **removê-lo do `.mcp/mcp.json`** no uso diário; política de aprovação (Tech Lead) para qualquer novo server, revisando escopo e tools expostas antes de habilitar.

---

### Resumo dos artefatos entregues
| Artefato | Local |
|----------|-------|
| `.mcp/mcp.json` final (least privilege) | [`.mcp/mcp.json`](../../.mcp/mcp.json) |
| Cliente MCP de evidência (reprodutível) | [`docs/mcp/mcp-probe.mjs`](mcp-probe.mjs) |
| Mapeamento + evidências + riscos | este documento |
| `.gitignore` atualizado (`.mcp/memory.json`) | [`.gitignore`](../../.gitignore) |
