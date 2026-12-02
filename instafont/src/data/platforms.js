// Apenas identidade visual das plataformas (cores, textos).
// Serviços, preços, limites e Service IDs vêm SEMPRE da API Five, via backend.
// As plataformas habilitadas e os domínios aceitos também vêm do backend
// (GET /api/five/platforms, configurado em settings.API_FIVE_PLATFORMS).

export const PLATFORM_THEMES = {
  instagram: {
    tagline: "Seguidores, curtidas, views e comentários.",
    linkPlaceholder: "https://www.instagram.com/seu_perfil",
    gradient: "from-fuchsia-600 via-pink-500 to-orange-400",
    text: "text-pink-600",
    soft: "bg-pink-50",
    ring: "ring-pink-500",
    button: "bg-linear-to-r from-fuchsia-600 via-pink-500 to-orange-400",
  },
  tiktok: {
    tagline: "Seguidores, curtidas, views e compartilhamentos.",
    linkPlaceholder: "https://www.tiktok.com/@seu_perfil",
    gradient: "from-slate-950 via-slate-900 to-cyan-900",
    text: "text-cyan-600",
    soft: "bg-cyan-50",
    ring: "ring-cyan-500",
    button: "bg-slate-900",
  },
  youtube: {
    tagline: "Inscritos, visualizações, curtidas e horas assistidas.",
    linkPlaceholder: "https://www.youtube.com/@seu_canal",
    gradient: "from-red-700 via-red-600 to-rose-500",
    text: "text-red-600",
    soft: "bg-red-50",
    ring: "ring-red-500",
    button: "bg-red-600",
  },
  linkedin: {
    tagline: "Seguidores, conexões e reações.",
    linkPlaceholder: "https://www.linkedin.com/in/seu_perfil",
    gradient: "from-sky-800 via-sky-700 to-blue-600",
    text: "text-sky-700",
    soft: "bg-sky-50",
    ring: "ring-sky-600",
    button: "bg-sky-700",
  },
};

const FALLBACK_THEME = {
  tagline: "Serviços disponíveis.",
  linkPlaceholder: "https://",
  gradient: "from-indigo-700 via-indigo-600 to-violet-500",
  text: "text-indigo-600",
  soft: "bg-indigo-50",
  ring: "ring-indigo-500",
  button: "bg-indigo-600",
};

export function getTheme(key) {
  return PLATFORM_THEMES[key] || FALLBACK_THEME;
}

// Lista usada só para elementos decorativos (hero, rodapé) antes do backend responder.
export const DECORATIVE_PLATFORMS = [
  { key: "instagram", name: "Instagram" },
  { key: "tiktok", name: "TikTok" },
  { key: "youtube", name: "YouTube" },
  { key: "linkedin", name: "LinkedIn" },
];
