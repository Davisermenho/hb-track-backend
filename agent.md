# agent.md — HB TRACK Monorepo (Root Context)

## 0) Objective
Comprimir contexto para IA (Copilot/Claude/Codex) e reduzir: (a) duplicação de componentes, (b) arquivos fora do lugar, (c) deriva de tipos TS, (d) violações Server/Client no Next App Router.

## 1) Hard Constraints (non-negotiable)
1. agent.md = mapa + invariantes + protocolos. Não é tutorial, changelog ou “boas práticas genéricas”.
2. Discover-before-create é obrigatório (seção 7). Editar/refatorar > criar/duplicar.
3. Um lugar canônico por tipo de artefato (seção 4). Exceções devem estar escritas aqui.
4. Política de versões: `*-v2` é canônico; legacy é freeze (seção 5).
5. Respeitar App Router boundaries (seção 6). Não “consertar” com `any`.
6. Não introduzir tooling novo (pnpm/nx/turbo repo/etc.) sem tarefa explícita.

## 2) Soft Guidelines (heuristics)
1. Barrels (`index.ts`) só com re-export puro (sem side effects). Evitar cadeias profundas/ciclos.
2. “No-any by default”: usar `unknown` + narrowing, e tipos canônicos (`src/types`).
3. Mudanças pequenas e coerentes: tocar poucos arquivos, com motivo explícito por arquivo.
4. Se um erro se repete, vira regra aqui (não vira workaround local).

## 3) Repo Map (canonical topology)
Root:
- `Hb Track - Backend/` (Python/FastAPI)
- `Hb Track - Fronted/` (Next.js 16, React 19, TypeScript 5.9, npm)
- `docs/` (documentação compartilhada)
- `tests/` (E2E cross-stack)
- `infra/` (infra)

Frontend (`Hb Track - Fronted/src`):
- `app/` (Next App Router; route groups)
- `components/ui/` (Shadcn UI base: Button, Dialog…)
- `components/common/` (cross-domain UI patterns)
- `components/<domain>/` (ex.: `training/`, `teams-v2/`, `competitions-v2/`)
- `features/` (fluxos complexos; ex.: `intake/`)
- `hooks/` (React Query hooks: `useDomain.ts`)
- `lib/` (api client, services, utils, validations)
- `types/` (tipos canônicos)
- `store/` (estado global, se existir)
- `design-system/` (tokens/ícones; hoje `icons.ts`)

TS aliases:
- `@/* -> src/*`
- `@/components/* -> src/components/*`
- `@/lib/* -> src/lib/*`
- `@/types/* -> src/types/*`
- `@/store/* -> src/store/*`

## 4) Location Rules (file placement)
UI base: `src/components/ui/<Component>.tsx`
Common: `src/components/common/<Thing>.tsx`
Domain: `src/components/<domain>/<Thing>.tsx`
Features: `src/features/<feature>/...`

React Query hooks (canônico): `src/hooks/use<Domain>.ts`
- Cada domínio define `queryKeys` (factory com `as const`) no próprio hook file.
- Hooks chamam services (abaixo), não fazem `fetch` direto.

Services layer (canônico): `src/lib/api/<domain>.ts`
- Services chamam o client (abaixo) e retornam tipos canônicos.

API client (único ponto): `src/lib/api/client.ts`
- Proibido chamar `fetch` direto fora daqui (salvo exceção explicitada).

Validations (canônico): `src/lib/validations/<domain>.ts`
- Schemas Zod centralizados e tipos via `z.infer`.

Tipos canônicos:
- Shared: `src/types/*`
- API shapes: `src/types/api/*` (criar se não existir; não espalhar em features)

Hooks “não React Query”:
- Se for infra/shared não ligada a domínio: `src/lib/hooks/*`
- Se for específico de domínio e só usado ali: `src/components/<domain>/hooks/*`

## 5) Versioning Policy (v2 canonical vs legacy freeze)
Canônico (features novas e correções):
- `src/components/teams-v2/`
- `src/components/competitions-v2/`

Legacy (freeze: sem features novas; apenas fix crítico ou migração):
- `src/components/teams/`
- `src/components/competitions/`

Regra: Se for “novo”, nasce em `*-v2`. Se for ajuste, preferir migrar imports para v2 ao invés de clonar.

## 6) Next.js App Router Boundaries (Server/Client + Barrels)
1. `src/app/**` é Server Component por padrão.
2. Componentes com hooks/event handlers/libs client-only devem ter `use client` no topo do arquivo.
3. Barrels não podem “esconder” client-only para consumo server.
   - Padrão recomendado:
     - `index.ts` = exports server-safe
     - `client.ts` (ou `client/index.ts`) = exports client-only
4. Se houver erro de boundary: corrigir por causa (mover import, wrapper client, split de barrel), não com `any`.

## 7) Anti-duplication Protocol (mandatory)
Antes de criar qualquer arquivo/componente/hook:
A) Classificar o artefato (UI / common / domain / feature / hook / service / type / validation).
B) Procurar existentes (nome + conceito + sinônimos) em paths canônicos (seção 4).
C) Se existir algo parecido: editar/refatorar.
D) Se criar for inevitável: justificar “por que não editar” e registrar onde procurou.

Comandos de busca:
- `git grep "<Token>"`
- `rg "<Token>"`
- fallback Windows: `findstr /s /i "<Token>" src\\*.ts src\\*.tsx`

Checklist de evidência (obrigatório na resposta da IA):
- “Procurei em: (1) … (2) … (3) comando …”
- “Decisão: editar/criar porque: <1 frase>”

## 8) TypeScript Contracts (strict mode)
Contexto: `strict` ativo; riscos recorrentes: `catch (error: any)`, `data?: any`, `result: any`.

Regras:
1. `error` é `unknown` por padrão. Narrowing obrigatório.
2. Payload/Response:
   - Services expõem assinaturas genéricas/fortes e retornam tipos canônicos.
   - Shapes vivem em `src/types/api/*` (não em componentes).
3. Proibido `as any` em resolver de forms como padrão.
   - Padrão canônico RHF+Zod:
     - `type FormData = z.infer<typeof schema>`
     - `useForm<FormData>({ resolver: zodResolver(schema) /* tipado */ })`
   - Se a lib exigir cast: permitir UM cast local e explícito para `Resolver<FormData>` (não `any`).
4. Dropdown/Autocomplete:
   - Tipo canônico único (ex.: `Option<T>`) em `src/types/ui/*` para evitar `any`.

## 9) Data Fetching Contracts (React Query + custom fetch)
Arquitetura canônica:
- Client: `src/lib/api/client.ts` (wrapper fetch, cookies `credentials: 'include'`, retry, error handling)
- Services: `src/lib/api/<domain>.ts`
- Hooks: `src/hooks/use<Domain>.ts` (React Query v5.90)

Regras:
1. Hooks não chamam `fetch` direto; chamam services.
2. Query keys sempre via factory `as const` e params estruturados.
3. Optimistic updates devem reutilizar helpers existentes (`src/lib/utils/optimisticHelpers.ts`) quando aplicável.

## 10) Execution Protocol for AI Changes (delivery format)
Antes de codar:
1. Plano em 5 bullets: objetivo, estratégia, arquivos-alvo, risco (boundary/typing), definição de pronto.
2. Lista de arquivos a tocar (paths).

Depois de codar:
1. Resumo do diff por arquivo (1 linha por arquivo).
2. Rodar (ou recomendar rodar) scripts npm existentes:
- `npm run lint`
- `npm run build`
- `npm run test:e2e` (quando mudança impactar fluxo de UI)

Recomendação (não obrigatória): adicionar `typecheck` separado (se o repo já tiver `typescript` disponível):
- `typecheck`: `tsc --noEmit`

## 11) Non-goals
- Não “limpar” o repo inteiro sem tarefa explícita de repo hygiene.
- Não renomear pasta `Hb Track - Fronted/` nem reestruturar monorepo (workspaces/turbo/nx) sem pedido.