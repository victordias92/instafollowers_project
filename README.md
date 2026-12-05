InstaFollowers
Plataforma de marketing digital e engajamento para redes sociais desenvolvida para ajudar criadores de conteúdo, influenciadores, empreendedores e marcas a ampliar sua presença digital por meio de soluções voltadas para engajamento e visibilidade.

🚀 Sobre o Projeto
O InstaFollowers é uma plataforma web criada para simplificar a contratação de serviços voltados ao crescimento de perfis em redes sociais. A aplicação oferece uma experiência intuitiva para aquisição de pacotes de seguidores, curtidas, visualizações e outros serviços de marketing digital.

O objetivo é conectar usuários a soluções que fortalecem sua presença online, aumentam o alcance de publicações e impulsionam o crescimento de suas redes sociais.

✨ Funcionalidades
Catálogo de serviços para redes sociais
Compra de pacotes de crescimento
Integração com gateway de pagamentos
Consulta de status dos pedidos
Interface responsiva para desktop e dispositivos móveis
Área administrativa para gerenciamento de serviços
Integração com APIs externas

🛠️ Tecnologias Utilizadas
Frontend
React
Vite
Tailwind CSS
JavaScript
Backend
Python
FastAPI
Integrações
API de pagamentos
APIs de automação e marketing digital
Cursor ferramenta de codificação IA.


📂 Estrutura do Projeto
frontend/
├── src/
├── public/
└── vite.config.js

backend/
├── app/
├── routes/
├── services/
└── main.py

⚙️ Instalação
Frontend (Node 22.13+ ou 20.19+)
Shell
cd instafont
npm ci                             # instala as versões travadas no package-lock.json
npm run dev
Backend (Python 3.12+)
Shell
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # preencha as chaves e a cotação USD/BRL
cd instafolowers
python manage.py migrate
python manage.py runserver
🚀 Deploy
Backend + PostgreSQL no Render (render.yaml) e frontend na Vercel (instafont/vercel.json).
Passo a passo em docs/deploy.md.

🔒 Segurança

Todas as transações são processadas pelo backend, garantindo maior segurança no tratamento de pagamentos e dados sensíveis dos usuários.

🎯 Objetivo

Fornecer uma plataforma moderna, segura e escalável para auxiliar usuários no fortalecimento de sua presença digital e no crescimento estratégico de suas redes sociais.

📄 Licença

Este projeto está disponível para fins de estudo e desenvolvimento.

.


