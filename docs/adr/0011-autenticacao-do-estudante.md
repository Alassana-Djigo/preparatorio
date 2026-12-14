# ADR 0011: Autenticação do estudante

Estado: aceite
Data: 2026-11-29

## Contexto

A Fase 3 introduz o registo, a entrada e a recuperação da palavra-passe. O documento de fluxos e wireframes deixou quatro questões em aberto: o serviço de email, como o estudante se identifica, a proteção de dados e a verificação do email. A plataforma não pode ter custos sem autorização e deve poder trocar de fornecedor sem reescrever o código.

## Decisão

1. Email: usa-se a camada de email do Django. No desenvolvimento e nos testes os emails escrevem-se no terminal. O fornecedor escolhe-se na fase de produção, depois de verificar os limites dos planos gratuitos, e a recuperação da palavra-passe só funciona por inteiro em produção quando existir um.
2. Identificação: o estudante entra com o nome de utilizador. O email é obrigatório no registo e único, sem distinguir maiúsculas, e a base de dados faz cumprir a unicidade (os emails vazios, de contas antigas, ficam de fora).
3. Proteção de dados: recolhe-se o mínimo (nome de utilizador, email e o hash da palavra-passe) e não há rastreadores. O registo é controlado pela opção `REGISTRATION_OPEN`, desligada por defeito e ligada no desenvolvimento. Com ela desligada, a página diz que o registo ainda não está aberto. Só se liga em produção depois de os termos e a política de privacidade terem sido revistos.
4. Verificação do email: não se verifica nesta fase. Revê-se quando houver fornecedor de email.

## Alternativas consideradas

- Escolher já um fornecedor de email: os limites dos planos gratuitos mudam, e ficávamos presos a uma conta.
- Gmail pessoal por SMTP: limites baixos, risco de bloqueio da conta e ligação do projeto a uma conta pessoal.
- Entrar com o email: exige código de autenticação próprio. Fica para depois, se os estudantes tiverem dificuldade com o nome de utilizador.
- Email opcional: quem não o desse nunca recuperaria a conta.
- Abrir já o registo com um texto genérico: recolheríamos dados de estudantes reais sem termos revistos.
- Verificar já o email: só se poderia testar em desenvolvimento.

## Consequências

- Uma migração nova no `accounts` (unicidade do email sem distinguir maiúsculas), que não afeta contas sem email.
- Enquanto não houver fornecedor de email, um email mal escrito impede a recuperação dessa conta. Como o registo fica fechado em produção, nenhuma conta real está em risco.
- Rever os termos, a privacidade e a idade mínima é uma tarefa fora do código, a fazer antes de abrir o registo.
- A opção `REGISTRATION_OPEN` chega com o registo, no pull request seguinte.
- A recuperação da palavra-passe é controlada pela opção `PASSWORD_RESET_ENABLED`, desligada por defeito e ligada no desenvolvimento, para que as ligações de recuperação não acabem escritas no terminal ou nos registos do servidor em produção. Liga-se quando houver um fornecedor de email configurado em `MAILERS`. A ligação enviada por email vale uma hora (`PASSWORD_RESET_TIMEOUT`).
