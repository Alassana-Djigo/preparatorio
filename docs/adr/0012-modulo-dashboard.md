# ADR 0012: Módulo dashboard para a área do estudante

Estado: aceite
Data: 2026-12-14

## Contexto

A área do estudante junta informação de vários módulos: por agora as universidades de `academics`, e mais tarde o plano de estudo, os simulados e o progresso. O mapa de módulos (`docs/arquitetura.md`) diz que o `accounts` e o `core` não dependem de nenhum outro módulo, por isso a página não pode viver em nenhum deles sem quebrar essa regra.

## Decisão

Cria-se o módulo `dashboard`, só de leitura. Pode depender de `accounts` e `academics` e, quando existirem, de `progress` e `exams`. Nenhum outro módulo depende dele. A regra de dependências passa a ser verificada por um teste que lê os imports de cada módulo, e que também falha se aparecer um módulo novo sem estar declarado.

## Alternativas consideradas

- Pôr a página no `accounts`: obrigava o `accounts` a depender do `academics`, e à medida que a área crescesse o `accounts` passaria a depender de tudo.
- Pôr a página no `core`: o `core` deixava de ser a base de que todos dependem sem depender de ninguém.
- Abrir uma exceção à regra: as exceções tornam-se hábito, e a arquitetura acaba por ter ciclos.

## Consequências

- Mais um módulo pequeno, e a arquitetura continua sem ciclos.
- O teste de arquitetura falha se alguém importar o que não deve, em vez de a regra depender da memória de quem revê o código.
- Cada módulo novo tem de ser declarado no teste com as suas dependências, o que obriga a pensar nelas logo no início.
