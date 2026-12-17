# ADR 0013: Modelo do conteúdo

Estado: aceite
Data: 2026-12-17

## Contexto

A Fase 4 acrescenta o que o estudante vai estudar. As universidades publicam os seus próprios programas de exame (a UAN, por exemplo, publica os tópicos por subcomissão), com numeração e texto próprios. Queremos escrever aulas e perguntas uma só vez, mesmo que várias universidades peçam a mesma matéria, e garantir que nada chega ao estudante sem uma pessoa o rever. O exame tem escolha múltipla e resposta aberta, com nota de 0 a 20 (informação do Allem, por confirmar).

## Decisão

1. Duas camadas. O programa oficial (`Syllabus` e `SyllabusItem`) é um dado oficial com fonte e verificação, como as universidades (ADR 0009). Os tópicos (`Topic`) são a nossa estrutura de matéria, e é a eles que se ligam as aulas e as perguntas. Cada item do programa aponta para um tópico.
2. Dois módulos novos: `content` (tópicos, programas e aulas), que depende de `academics`, e `exercises` (perguntas e opções), que depende de `content`.
3. Revisão obrigatória. Aulas e perguntas têm o estado rascunho ou revisto, e só o revisto chega ao estudante, com quem reviu e quando. O texto escrito com ajuda de IA fica registado e é sempre rascunho até uma pessoa o rever.
4. Só conteúdo original: não se copiam provas anteriores nem manuais.
5. Os dois tipos de pergunta do exame: escolha múltipla (pelo menos duas opções e exatamente uma certa) e resposta aberta. A correção das respostas abertas começa pelo mais simples (mostrar a resolução), e a validação com IA fica para a Fase 6.
6. A cotação de 0 a 20 pertence ao simulado e não à pergunta: o simulado terá um modelo de prova configurável.
7. A primeira fatia é a Matemática do programa de Ciências Exactas da UAN.

## Alternativas consideradas

- Uma só camada, com aulas e perguntas ligadas ao programa de cada universidade: mais simples no início, mas obriga a duplicar tudo quando entrar a segunda universidade, e migrar dados depois é caro.
- Publicar conteúdo escrito por IA sem revisão: mais rápido, mas num exame um erro de matemática custa caro ao estudante, e a confiança perde-se de uma vez.
- Partir de provas anteriores: dava perguntas realistas, mas há direitos de autor e não temos permissão.
- Guardar a cotação na pergunta: o número de perguntas e a cotação variam muito, por isso fixá-las na pergunta não serve.

## Consequências

- Há mais uma tabela do que o mínimo (a ligação entre o programa e os tópicos), em troca de não duplicar conteúdo.
- O ritmo de publicação depende de revisão humana, e é de propósito.
- O teste de arquitetura passa a declarar `content` e `exercises` quando os módulos forem criados.
- Ficam por decidir, em ADRs próprios: como mostrar fórmulas, o formato de texto das aulas e a duração do exame.
