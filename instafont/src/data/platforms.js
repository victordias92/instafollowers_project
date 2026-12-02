// Catálogo exibido na landing page.
//
// REGRA DE NEGÓCIO: o preço cobrado é SEMPRE definido no backend
// (core/services/order_service.py -> PACKAGES). O campo `price` aqui é apenas
// para exibição e precisa espelhar o backend. O frontend envia só o `id` do pacote.
//
// Um plano só fica comprável (`available: true`) quando o `id` existe no backend.
// Para liberar YouTube, TikTok ou LinkedIn: cadastre o pacote em PACKAGES e
// PACKAGE_SERVICE_MAP no Django e depois marque `available: true` aqui.

export const PLATFORMS = [
  {
    key: "instagram",
    name: "Instagram",
    tagline: "Seguidores reais para dar prova social ao seu perfil.",
    handleLabel: "@ do Instagram (ex: seu_perfil)",
    theme: {
      gradient: "from-fuchsia-600 via-pink-500 to-orange-400",
      text: "text-pink-600",
      soft: "bg-pink-50",
      ring: "ring-pink-500",
      button: "bg-linear-to-r from-fuchsia-600 via-pink-500 to-orange-400",
    },
    services: ["Seguidores", "Curtidas", "Views em Reels"],
    plans: [
      {
        id: "Iniciante",
        title: "Iniciante",
        amount: "50",
        unit: "seguidores",
        price: "0,10",
        features: ["Entrega em minutos", "Sem pedir senha", "Ideal para testar"],
        available: true,
      },
      {
        id: "Intermediário",
        title: "Intermediário",
        amount: "2.000",
        unit: "seguidores",
        price: "49,00",
        features: ["Entrega gradual e natural", "Reposição garantida", "Suporte prioritário"],
        available: true,
        highlight: true,
      },
      {
        id: "Influenciador",
        title: "Influenciador",
        amount: "5.000",
        unit: "seguidores",
        price: "99,00",
        features: ["Patamar para atrair marcas", "Reposição garantida", "Suporte VIP"],
        available: true,
      },
    ],
  },
  {
    key: "youtube",
    name: "YouTube",
    tagline: "Mais inscritos e visualizações para destravar a monetização.",
    handleLabel: "Link do canal ou vídeo",
    theme: {
      gradient: "from-red-700 via-red-600 to-rose-500",
      text: "text-red-600",
      soft: "bg-red-50",
      ring: "ring-red-500",
      button: "bg-red-600",
    },
    services: ["Inscritos", "Visualizações", "Curtidas"],
    plans: [
      { id: "yt-inscritos", title: "Inscritos", amount: "500", unit: "inscritos", features: ["Rumo aos 1.000 inscritos", "Entrega gradual"], available: false },
      { id: "yt-views", title: "Visualizações", amount: "10.000", unit: "views", features: ["Retenção natural", "Início rápido"], available: false, highlight: true },
      { id: "yt-likes", title: "Curtidas", amount: "1.000", unit: "curtidas", features: ["Mais relevância no algoritmo", "Entrega rápida"], available: false },
    ],
  },
  {
    key: "tiktok",
    name: "TikTok",
    tagline: "Empurrão inicial para seus vídeos chegarem ao For You.",
    handleLabel: "@ do TikTok ou link do vídeo",
    theme: {
      gradient: "from-slate-950 via-slate-900 to-cyan-900",
      text: "text-cyan-600",
      soft: "bg-cyan-50",
      ring: "ring-cyan-500",
      button: "bg-slate-900",
    },
    services: ["Seguidores", "Curtidas", "Visualizações"],
    plans: [
      { id: "tt-seguidores", title: "Seguidores", amount: "1.000", unit: "seguidores", features: ["Perfil com autoridade", "Sem pedir senha"], available: false },
      { id: "tt-views", title: "Visualizações", amount: "50.000", unit: "views", features: ["Impulso para o For You", "Início imediato"], available: false, highlight: true },
      { id: "tt-likes", title: "Curtidas", amount: "2.000", unit: "curtidas", features: ["Engajamento visível", "Entrega rápida"], available: false },
    ],
  },
  {
    key: "linkedin",
    name: "LinkedIn",
    tagline: "Autoridade profissional para você e para sua empresa.",
    handleLabel: "Link do perfil ou da página",
    theme: {
      gradient: "from-sky-800 via-sky-700 to-blue-600",
      text: "text-sky-700",
      soft: "bg-sky-50",
      ring: "ring-sky-600",
      button: "bg-sky-700",
    },
    services: ["Seguidores", "Conexões", "Reações"],
    plans: [
      { id: "li-seguidores", title: "Seguidores", amount: "500", unit: "seguidores", features: ["Perfil pessoal ou página", "Entrega gradual"], available: false },
      { id: "li-pagina", title: "Página da empresa", amount: "1.000", unit: "seguidores", features: ["Credibilidade B2B", "Reposição garantida"], available: false, highlight: true },
      { id: "li-reacoes", title: "Reações", amount: "200", unit: "reações", features: ["Posts com mais alcance", "Início rápido"], available: false },
    ],
  },
];

export const PLATFORM_BY_KEY = Object.fromEntries(PLATFORMS.map((p) => [p.key, p]));
