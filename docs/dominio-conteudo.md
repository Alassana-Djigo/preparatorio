# Domínio do conteúdo

Este documento descreve como a plataforma guarda o que o estudante vai estudar: o programa oficial do exame, os tópicos, as aulas e as perguntas. Complementa o [domínio académico](dominio-academico.md) e as decisões do [ADR 0013](adr/0013-modelo-do-conteudo.md).

## O que sabemos do exame

| Informação | Valor | Origem |
|---|---|---|
| Quem organiza | Cada universidade publica o seu exame de acesso e os seus tópicos | Documento da UAN |
| Programa oficial | A UAN publica "Tópicos para o exame de acesso" por subcomissão (por exemplo, Ciências Exactas, para as faculdades de Ciências Naturais e de Engenharia) | Documento da UAN, 2026/2027 |
| Disciplinas das Ciências Exactas | Matemática, Física, Química, Desenho e Geometria Descritiva, Língua Portuguesa | Documento da UAN |
| Tópicos de Matemática | 20 tópicos, numerados, de 10.ª a 12.ª classe, com subtópicos | Documento da UAN |
| Tipos de pergunta | Escolha múltipla e resposta aberta | Dito pelo Allem, por confirmar |
| Nota | De 0 a 20 | Dito pelo Allem, por confirmar |
| Número de perguntas | Varia muito | Dito pelo Allem, por confirmar |
| Duração da prova | Ainda não sabemos | Por descobrir |

O documento da UAN tem pequenas gralhas na numeração (por exemplo, um subtópico "3.5" dentro do tópico 4). Guardamos o texto e a numeração tal como estão, para se poder comparar com o original, e a nossa ordem é um campo à parte.

## Conceitos

- **Programa oficial** (`Syllabus`): a lista de tópicos que uma universidade publica para um ciclo de admissão e uma área. É um dado oficial, com fonte e verificação, como as universidades e os cursos. A instituição vem do concurso de acesso.
- **Item do programa** (`SyllabusItem`): uma linha desse documento, com a numeração e o texto como foram publicados. Os itens não têm verificação própria: o programa é verificado por inteiro, depois de comparado com o documento.
- **Tópico** (`Topic`): a matéria tal como nós a ensinamos, organizada por disciplina e classe, com subtópicos. É a nossa estrutura, e é a ela que se ligam as aulas e as perguntas.
- **Aula** (`Lesson`): um texto explicativo de um tópico.
- **Pergunta** (`Question`) e **opção** (`Choice`): um exercício de um tópico, de escolha múltipla ou de resposta aberta.

Porque duas camadas, o programa oficial e os tópicos? Porque universidades diferentes pedem partes diferentes da mesma matéria. Se as aulas e as perguntas se ligassem ao programa de cada universidade, teríamos de as duplicar para cada uma. Assim, escreve-se uma vez, e cada programa oficial aponta para os tópicos que pede.

## Diagrama

```mermaid
erDiagram
    SUBJECT ||--o{ TOPIC : "tem"
    TOPIC ||--o{ TOPIC : "subtópicos"
    TOPIC ||--o{ LESSON : "tem"
    TOPIC ||--o{ QUESTION : "tem"
    QUESTION ||--o{ CHOICE : "tem"
    ADMISSION_CYCLE ||--o{ SYLLABUS : "tem"
    SYLLABUS ||--o{ SYLLABUS_ITEM : "lista"
    TOPIC ||--o{ SYLLABUS_ITEM : "é pedido em"
    TOPIC {
        string title
        int grade "10, 11 ou 12"
        int position
    }
    SYLLABUS_ITEM {
        string official_label "numeração como publicada"
        string official_text "texto como publicado"
        int position
    }
    LESSON {
        string title
        text body "Markdown com fórmulas"
        string review_status "rascunho ou revisto"
    }
    QUESTION {
        string kind "escolha múltipla ou resposta aberta"
        text statement
        text solution
        string review_status "rascunho ou revisto"
    }
    CHOICE {
        string text
        bool is_correct
    }
```

O `Subject`, a `Institution` e o `AdmissionCycle` já existem no módulo `academics`.

## Módulos

| Módulo | O que tem | Depende de |
|---|---|---|
| `content` | `Topic`, `Syllabus`, `SyllabusItem` e `Lesson` | `academics` |
| `exercises` | `Question` e `Choice` | `content` |

Os dois módulos são novos. As dependências vão só num sentido (o `academics` não conhece o `content`, e o `content` não conhece o `exercises`), como no [mapa de módulos](arquitetura.md) e no [ADR 0012](adr/0012-modulo-dashboard.md), e o teste de arquitetura passa a vigiá-las.

## Regras

1. **O programa oficial segue a regra da proveniência** do ADR 0009: só chega ao estudante o que for oficial e verificado, e a demonstração só aparece com a opção ligada e com a etiqueta.
2. **Aulas e perguntas só chegam ao estudante depois de revistas por uma pessoa.** Têm o estado `rascunho` ou `revisto`, e o revisto guarda quem reviu e quando. Um rascunho nunca aparece a um estudante, mesmo que o texto esteja certo.
3. **Texto de IA é sempre rascunho.** Se uma aula ou pergunta for escrita com ajuda de IA, fica registado, e só passa a revista depois de uma pessoa a ler e a corrigir.
4. **Conteúdo original.** Não se copiam provas anteriores nem os manuais da bibliografia, por causa dos direitos de autor. As perguntas inspiram-se nos tópicos oficiais, e não no texto de provas de outros.
5. **Uma pergunta de escolha múltipla revista tem pelo menos duas opções e exatamente uma certa.**
6. **Os tópicos de um programa oficial não verificado não aparecem ao estudante**, tal como as instituições.

## Perguntas de resposta aberta

A correção automática tem níveis, e começamos pelo mais simples:

1. **Mostrar a resolução** depois de o estudante tentar, para ele se comparar e marcar se acertou.
2. **Comparar a resposta final**, quando for um número ou uma expressão, de forma automática. Fica para o professor com IA, que valida a matemática (Fase 6).
3. **Avaliar os passos** com uma grelha de correção e feedback. Também fica para a Fase 6.

## Notas e simulados

A nota do exame é de 0 a 20 e o número de perguntas varia muito. Por isso o simulado (Fase 8) não terá um número fixo de perguntas: terá um **modelo de prova** configurável, com o número de perguntas, a mistura de escolha múltipla e resposta aberta, a duração e a cotação de cada pergunta, de forma a somar 20.

## Primeira fatia: UAN, Ciências Exactas, Matemática

Construímos a cadeia inteira com uma só disciplina antes de a alargar:

1. Este documento e o ADR 0013.
2. O módulo `content` com `Topic`, `Syllabus` e `SyllabusItem`, no administrador, com a regra de visibilidade.
3. Um ficheiro de dados com os 20 tópicos de Matemática tal como estão no documento da UAN, e um comando que o importa como "oficial, por verificar". O Allem verifica contra o PDF.
4. A página do programa de Matemática, para o estudante, por classe.
5. As aulas, com fórmulas (decisão própria num ADR).
6. O módulo `exercises` e a prática de perguntas.

## Importar um programa oficial

Os programas entram por um ficheiro de dados e um comando, e não à mão:

```bash
python manage.py import_syllabus content/data/uan-2026-2027-ciencias-exactas-matematica.json --dry-run
python manage.py import_syllabus content/data/uan-2026-2027-ciencias-exactas-matematica.json
```

O primeiro só mostra o que faria. Tudo entra como **oficial e por verificar**, por isso nada aparece aos estudantes. Para verificar, compara os itens com o documento no administrador (Conteúdo, Programas oficiais) e marca como verificados, por esta ordem: a instituição, o concurso de acesso e o programa. Só quando os três estão verificados é que os tópicos chegam ao estudante. O comando recusa importar outra vez a mesma disciplina no mesmo programa.

## Por decidir

- A duração do exame de Matemática da UAN.
- Como mostrar fórmulas matemáticas nas páginas (será um ADR próprio, quando chegarmos às aulas).
- Se a aula e a pergunta aceitam um vídeo ligado (o Allem tem um canal de matemática).
- Os restantes programas: Física, Química, Desenho e Língua Portuguesa, e as outras áreas e universidades.
